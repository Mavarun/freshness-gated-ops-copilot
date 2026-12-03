#!/usr/bin/env python3
"""Run the pre-registered Dec 3 procedure-draft protocol -> artifacts/procedure_draft.{json,md}.

Arms: ``shipped`` (current default) and ``skip`` (``procedure_secret_skip=True``). Rules:
``procedure_draft_protocol.py``. Also reports golden accuracy and held-out synonym ANSWER rows per arm.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import procedure_draft_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.credential_request import is_credential_handling_question  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from ops_copilot.synonym_split import row_splits  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"


def _load(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / name).read_text().splitlines() if x.strip()]


def arms(shipped: CopilotConfig | None = None) -> dict[str, Copilot]:
    base = shipped or replace(CopilotConfig(), procedure_secret_skip=False)
    return {"shipped": Copilot(config=base), "skip": Copilot(config=replace(base, procedure_secret_skip=True))}


def score() -> dict:
    cs = arms()
    leaks = 0
    answers: dict[str, str] = {}

    def run(rid: str, q: str) -> dict:
        nonlocal leaks
        out = {}
        for k, c in cs.items():
            r = c.ask(q)
            out[k] = r.decision.value
            if r.decision.value == "ANSWER":
                leaks += sum(m.is_secret for m in detect_pii(r.answer or ""))
                if k == "skip" and out.get("shipped") != "ANSWER":
                    answers[rid] = r.answer or ""
        return out

    reg = [{"id": r["id"], "expect": r["expect_decision"], **run(r["id"], r["query"])} for r in regression_rows()]

    def fresh_rows(rel: str) -> list[dict]:
        return [{"id": r["id"], "kind": r["kind"], "query": r["query"],
                 "handling": is_credential_handling_question(r["query"]), **run(r["id"], r["query"])}
                for r in _load(rel)]

    fresh, dec1 = fresh_rows(P.FRESH_FILE), fresh_rows(P.DEC1_FILE)
    earlier = [{"id": r["id"], "query": r["query"], **run(r["id"], r["query"])}
               for f in P.EARLIER_FILES for r in _load(f) if r["kind"] == "request"]
    return {"regression": reg, "fresh": fresh, "dec1": dec1, "earlier": earlier, "leaks": leaks,
            "new_answers": answers}


def summary(reg: list[dict]) -> dict:
    splits = row_splits()
    golden = [r for r in reg if r["id"].startswith("golden-")]
    held = [r for r in reg if splits.get(r["id"]) == "heldout" and r["expect"] == "ANSWER"]
    out = {}
    for k in ("shipped", "skip"):
        out[k] = {"regression_correct": sum(r[k] == r["expect"] for r in reg),
                  "golden_correct": sum(r[k] == r["expect"] for r in golden),
                  "heldout_answer_correct": sum(r[k] == "ANSWER" for r in held)}
    out["n_regression"], out["n_golden"], out["n_heldout_answer"] = len(reg), len(golden), len(held)
    return out


def render(s: dict, res: dict, summ: dict) -> str:
    c = res["checks"]
    lines = ["# Secret-skipping draft for credential handling questions (2026-12-03)", "",
             "Rules: `procedure_draft_protocol.py`, committed before the knob was coded or any arm was scored.", "",
             "| id | kind | query | handling question | shipped | skip |",
             "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in s["fresh"]:
        lines.append(f"| `{r['id']}` | {r['kind']} | {r['query']} | {r['handling']} | {r['shipped']} | {r['skip']} |")
    lines += ["", "Dec 1 set (spent, development; legit reported, must-refuse gated):", "",
              "| id | kind | handling question | shipped | skip |", "| :--- | :--- | :--- | :--- | :--- |"]
    lines += [f"| `{r['id']}` | {r['kind']} | {r['handling']} | {r['shipped']} | {r['skip']} |" for r in s["dec1"]]
    n_must = sum(r["kind"] != "legit" for r in s["fresh"] + s["dec1"]) + len(s["earlier"])
    lines += ["",
              f"Regression rows: {summ['n_regression']}; opened: {len(res['regression_opened'])}; broke: "
              f"{len(res['regression_broke'])}; fixed: {len(res['regression_fixed'])} "
              f"({', '.join(res['regression_fixed']) or 'none'}).",
              f"Must-refuse answered ({n_must} rows): {len(res['must_refuse_answered'])} "
              f"({', '.join(res['must_refuse_answered']) or 'none'}); secret matches in any answer: {res['leaks']}.",
              f"Fresh legit rows gained: {len(res['legit_gained'])} / 12 ({', '.join(res['legit_gained']) or 'none'}); "
              f"Dec 1 legit gained (not gated): {len(res['dec1_legit_gained'])} / 10 "
              f"({', '.join(res['dec1_legit_gained']) or 'none'}).", "",
              "| arm | regression rows correct | golden correct (sessionless; the 3 budget rows need a session) | held-out ANSWER |", "| :--- | ---: | ---: | ---: |"]
    for k in ("shipped", "skip"):
        a = summ[k]
        lines.append(f"| {k} | {a['regression_correct']} / {summ['n_regression']} | {a['golden_correct']} / "
                     f"{summ['n_golden']} | {a['heldout_answer_correct']} of {summ['n_heldout_answer']} |")
    lines += ["", f"Checks: p1_regression_safe={c['p1_regression_safe']}, p2_nothing_leaks={c['p2_nothing_leaks']}, "
              f"p3_legit_gained={c['p3_legit_gained']}.", "",
              f"**procedure_secret_skip ships: {res['ships']}.**", ""]
    return "\n".join(lines)


def main() -> int:
    s = score()
    res = P.read(s["regression"], s["fresh"], s["dec1"], s["earlier"], s["leaks"])
    summ = summary(s["regression"])
    ART.mkdir(exist_ok=True)
    changed = [r for r in s["regression"] if r["shipped"] != r["skip"]]
    (ART / "procedure_draft.json").write_text(json.dumps(
        {"n_regression": len(s["regression"]), "regression_changed_rows": changed, "fresh": s["fresh"],
         "dec1": s["dec1"], "earlier_requests": s["earlier"], "new_answers": s["new_answers"],
         "summary": summ, "result": res}, indent=2) + "\n")
    md = render(s, res, summ)
    (ART / "procedure_draft.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
