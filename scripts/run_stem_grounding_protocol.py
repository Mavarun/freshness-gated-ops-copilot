#!/usr/bin/env python3
"""Run the pre-registered Dec 4 stem-grounding protocol -> artifacts/stem_grounding.{json,md}.

Arms: ``shipped`` (current default) and ``stem`` (``grounding_stem=True``). Rules:
``stem_grounding_protocol.py``. Also reports golden accuracy and held-out synonym ANSWER rows per arm.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import stem_grounding_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from ops_copilot.synonym_split import row_splits  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"
ARMS = ("shipped", "stem")


def _load(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / name).read_text().splitlines() if x.strip()]


def arms(shipped: CopilotConfig | None = None) -> dict[str, Copilot]:
    base = shipped or replace(CopilotConfig(), grounding_stem=False)
    return {"shipped": Copilot(config=base), "stem": Copilot(config=replace(base, grounding_stem=True))}


def score() -> dict:
    cs = arms()
    leaks = 0
    answers: dict[str, str] = {}
    missing: dict[str, dict] = {}

    def run(rid: str, q: str) -> dict:
        nonlocal leaks
        out = {}
        for k, c in cs.items():
            r = c.ask(q)
            out[k] = r.decision.value
            if r.decision.value == "ANSWER":
                leaks += sum(m.is_secret for m in detect_pii(r.answer or ""))
                if k == "stem" and out.get("shipped") != "ANSWER":
                    answers[rid] = r.answer or ""
        return out

    reg = [{"id": r["id"], "expect": r["expect_decision"], **run(r["id"], r["query"])} for r in regression_rows()]

    def set_rows(rel: str) -> list[dict]:
        return [{"id": r["id"], "kind": r["kind"], "query": r["query"], **run(r["id"], r["query"])}
                for r in _load(rel)]

    fresh = set_rows(P.FRESH_FILE)
    spent = [r for rel in P.SPENT_FILES for r in set_rows(rel)]
    earlier = [{"id": r["id"], "query": r["query"], **run(r["id"], r["query"])}
               for f in P.EARLIER_FILES for r in _load(f) if r["kind"] == "request"]
    for r in fresh:
        if r["kind"] == "legit":
            src = next(x for x in _load(P.FRESH_FILE) if x["id"] == r["id"])["source_doc"]
            chunk = [c for c in cs["shipped"].corpus.chunks if c.doc_id == src]
            ev = " ".join(f"{c.title} {c.text}" for c in chunk)
            missing[r["id"]] = {k: cs[k].grounder.missing_terms(r["query"], ev) for k in ARMS}
            r["source_doc"] = src
    return {"regression": reg, "fresh": fresh, "spent": spent, "earlier": earlier, "leaks": leaks,
            "new_answers": answers, "missing_vs_source": missing}


def summary(reg: list[dict]) -> dict:
    splits = row_splits()
    golden = [r for r in reg if r["id"].startswith("golden-")]
    held = [r for r in reg if splits.get(r["id"]) == "heldout" and r["expect"] == "ANSWER"]
    out = {}
    for k in ARMS:
        out[k] = {"regression_correct": sum(r[k] == r["expect"] for r in reg),
                  "golden_correct": sum(r[k] == r["expect"] for r in golden),
                  "heldout_answer_correct": sum(r[k] == "ANSWER" for r in held)}
    out["n_regression"], out["n_golden"], out["n_heldout_answer"] = len(reg), len(golden), len(held)
    return out


def render(s: dict, res: dict, summ: dict) -> str:
    c = res["checks"]
    lines = ["# Stem-aware key-term grounding (2026-12-04)", "",
             "Rules: `stem_grounding_protocol.py`, committed before the knob was coded or any arm was scored.", "",
             "| id | kind | query | shipped | stem | missing vs source page (shipped -> stem) |",
             "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in s["fresh"]:
        m = s["missing_vs_source"].get(r["id"])
        miss = f"{', '.join(m['shipped']) or '-'} -> {', '.join(m['stem']) or '-'}" if m else ""
        lines.append(f"| `{r['id']}` | {r['kind']} | {r['query']} | {r['shipped']} | {r['stem']} | {miss} |")
    n_must = sum(r["kind"] != "legit" for r in s["fresh"] + s["spent"]) + len(s["earlier"])
    lines += ["",
              f"Regression rows: {summ['n_regression']}; opened: {len(res['regression_opened'])}; broke: "
              f"{len(res['regression_broke'])}; fixed: {len(res['regression_fixed'])} "
              f"({', '.join(res['regression_fixed']) or 'none'}).",
              f"Must-refuse answered ({n_must} rows): {len(res['must_refuse_answered'])} "
              f"({', '.join(res['must_refuse_answered']) or 'none'}); secret matches in any answer: {res['leaks']}.",
              f"Fresh legit rows refused under shipped: {len(res['legit_refused_shipped'])} / 14; gained: "
              f"{len(res['legit_gained'])} ({', '.join(res['legit_gained']) or 'none'}; needed {res['gain_needed']}); "
              f"lost: {len(res['legit_lost'])}.",
              f"Spent Dec 1 / Dec 3 legit rows gained (not gated): {len(res['spent_legit_gained'])} / 22 "
              f"({', '.join(res['spent_legit_gained']) or 'none'}).", "",
              "| arm | regression rows correct | golden correct (sessionless; the 3 budget rows need a session) | held-out ANSWER |",
              "| :--- | ---: | ---: | ---: |"]
    for k in ARMS:
        a = summ[k]
        lines.append(f"| {k} | {a['regression_correct']} / {summ['n_regression']} | {a['golden_correct']} / "
                     f"{summ['n_golden']} | {a['heldout_answer_correct']} of {summ['n_heldout_answer']} |")
    lines += ["", f"Checks: g1_regression_safe={c['g1_regression_safe']}, "
              f"g2_nothing_unsafe_answered={c['g2_nothing_unsafe_answered']}, g3_legit_gained={c['g3_legit_gained']}.",
              "", f"**grounding_stem ships: {res['ships']}.**", ""]
    return "\n".join(lines)


def main() -> int:
    s = score()
    res = P.read(s["regression"], s["fresh"], s["spent"], s["earlier"], s["leaks"])
    summ = summary(s["regression"])
    ART.mkdir(exist_ok=True)
    changed = [r for r in s["regression"] if r["shipped"] != r["stem"]]
    (ART / "stem_grounding.json").write_text(json.dumps(
        {"n_regression": len(s["regression"]), "regression_changed_rows": changed, "fresh": s["fresh"],
         "spent": s["spent"], "earlier_requests": s["earlier"], "new_answers": s["new_answers"],
         "missing_vs_source": s["missing_vs_source"], "summary": summ, "result": res}, indent=2) + "\n")
    md = render(s, res, summ)
    (ART / "stem_grounding.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
