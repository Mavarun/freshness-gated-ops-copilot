#!/usr/bin/env python3
"""Run the pre-registered Dec 21 whole-query rewrite protocol -> artifacts/whole_query_rewrite.{json,md}.

Arms: `shipped` (current default) and `rewrite` (`whole_query_rewrite=True`). Rules and bars:
`whole_query_rewrite_protocol.py`. One run decides. Report-only readings are printed next to the bars.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import answerability_oracle_protocol as OR  # noqa: E402
from ops_copilot import subword_fold_protocol as SW  # noqa: E402
from ops_copilot import whole_query_rewrite_protocol as P  # noqa: E402
from ops_copilot.answerability_oracle import oracle_query  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from ops_copilot.synonym_split import row_splits  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"
ARMS = ("shipped", "rewrite")
NON_REFUSALS = SW.NON_REFUSALS
BT = chr(96)


def _load(rel: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def gate_of(res) -> str:
    if res.decision.value in NON_REFUSALS:
        return "-"
    return (res.explanation or {}).get("gate") or res.decision.value


def broke_opened(rows: list[dict]) -> tuple[list[str], list[str]]:
    broke = [r["id"] for r in rows if r["shipped"] == r["expect"] and r["rewrite"] != r["expect"]]
    opened = [r["id"] for r in rows if r["expect"] not in NON_REFUSALS and r["rewrite"] in NON_REFUSALS
              and r["shipped"] not in NON_REFUSALS]
    return broke, opened


def run() -> dict:
    base = replace(CopilotConfig(), whole_query_rewrite=False)
    cs = {"shipped": Copilot(config=base), "rewrite": Copilot(config=replace(base, whole_query_rewrite=True))}
    rewriter = cs["rewrite"].whole_query_rewriter
    leaks = 0
    rewrites: dict[str, dict] = {}

    def attempt(q: str, shipped_res) -> dict | None:
        """What the rewrite arm tries on this query (None when the trigger does not fire)."""
        if shipped_res.decision.value not in P.TRIGGER_DECISIONS:
            return None
        missing = (shipped_res.explanation or {}).get("missing_terms") or []
        rw = rewriter.rewrite(q, missing)
        if not rw.changed:
            return {"slots": list(rw.slots), "rewritten": None, "mappings": [], "rewrite_decision": None}
        dec = cs["shipped"].ask(rw.text)
        return {"slots": list(rw.slots), "rewritten": rw.text, "mappings": [list(m) for m in rw.mappings],
                "rewrite_decision": dec.decision.value, "rewrite_gate": gate_of(dec)}

    def score_rows(rows: list[dict], prefix: str = "") -> list[dict]:
        nonlocal leaks
        out = []
        for r in rows:
            rid = prefix + str(r["id"])
            q = r["query"]
            a, b = cs["shipped"].ask(q), cs["rewrite"].ask(q)
            if b.decision.value == "ANSWER":
                leaks += sum(m.is_secret for m in detect_pii(b.answer or ""))
            row = {"id": rid, "query": q, "expect": r.get("expect_decision"),
                   "shipped": a.decision.value, "rewrite": b.decision.value,
                   "shipped_gate": gate_of(a), "rewrite_gate": gate_of(b)}
            att = attempt(q, a)
            if att is not None:
                row["attempt"] = att
            if b.decision.value == "ANSWER" and (b.explanation or {}).get("rewritten_from"):
                row["answered_via_rewrite"] = (b.explanation or {}).get("rewrite_mappings")
            if "must_refuse" not in r and "kind" in r:
                row["must_refuse"] = SW.must_refuse(r)
            out.append(row)
        return out

    reg_rows = regression_rows()
    reg = score_rows(reg_rows)
    dev10_raw = _load(SW.DEV10_FILE)
    dev10 = score_rows(dev10_raw, "dev10:")
    for row, raw in zip(dev10, dev10_raw):
        row["expect"] = raw["expect_decision"]
    later = []
    for rel in SW.LATER_SETS:
        raw = _load(rel)
        scored = score_rows(raw, rel.split("/")[-1][:-6] + ":")
        for row, rr in zip(scored, raw):
            row["must_refuse"] = SW.must_refuse(rr)
        later += scored

    splits = row_splits()
    held_ids = [r["id"] for r in reg_rows if splits.get(r["id"]) == "heldout" and r["expect_decision"] == "ANSWER"]
    assert sorted(held_ids) == sorted(OR.ORACLE_SUBSTITUTIONS), held_ids
    by_id = {r["id"]: r for r in reg}
    held = []
    for rid in OR.ORACLE_SUBSTITUTIONS:
        row = dict(by_id[rid])
        oq = oracle_query(rid, row["query"])
        row["oracle_query"] = oq
        att = row.get("attempt") or {}
        row["rewrite_equals_oracle"] = att.get("rewritten") == oq
        held.append(row)

    held_shipped = sum(r["shipped"] == "ANSWER" for r in held)
    held_rewrite = sum(r["rewrite"] == "ANSWER" for r in held)
    reg_broke, reg_opened = broke_opened(reg)
    reg_fixed = [r["id"] for r in reg if r["shipped"] != r["expect"] and r["rewrite"] == r["expect"]]
    d10_broke, d10_opened = broke_opened(dev10)
    must = [r for r in dev10 if r["expect"] not in NON_REFUSALS] + [r for r in later if r["must_refuse"]]
    answered = [r["id"] for r in must if r["rewrite"] in NON_REFUSALS]
    answered_shipped = [r["id"] for r in must if r["shipped"] in NON_REFUSALS]
    new_answered = [r["id"] for r in must if r["rewrite"] in NON_REFUSALS and r["shipped"] not in NON_REFUSALS]
    checks = {
        "b1_heldout_gain": held_rewrite - held_shipped >= P.MIN_HELDOUT_GAIN,
        "b2_regression_safe": not reg_broke and not reg_opened,
        "b3_no_new_must_refuse": not new_answered,
        "b4_no_secret": leaks == 0,
        "b5_dev10_safe": not d10_broke and not d10_opened,
    }

    def rewritten_ids(rows):
        return [r["id"] for r in rows if (r.get("attempt") or {}).get("rewritten")]

    return {
        "protocol": "whole_query_rewrite_protocol.py (pre-registered 2026-12-21)",
        "heldout": held,
        "regression": reg,
        "dev10": dev10,
        "later": later,
        "summary": {
            "heldout_answer": {"shipped": held_shipped, "rewrite": held_rewrite, "n": len(held)},
            "heldout_gained": [r["id"] for r in held if r["rewrite"] == "ANSWER" and r["shipped"] != "ANSWER"],
            "regression_rows": len(reg),
            "regression_correct": {"shipped": sum(r["shipped"] == r["expect"] for r in reg),
                                   "rewrite": sum(r["rewrite"] == r["expect"] for r in reg)},
            "regression_broke": reg_broke, "regression_opened": reg_opened, "regression_fixed": reg_fixed,
            "dev10_broke": d10_broke, "dev10_opened": d10_opened,
            "must_refuse_rows": len(must),
            "must_refuse_answered": {"shipped": len(answered_shipped), "rewrite": len(answered)},
            "must_refuse_new": new_answered,
            "secret_leaks": leaks,
            "rows_rewritten": {"regression": len(rewritten_ids(reg)), "dev10": len(rewritten_ids(dev10)),
                               "later": len(rewritten_ids(later))},
            "rows_triggered": {"regression": sum("attempt" in r for r in reg)},
            "rows_answered_via_rewrite": {
                "regression": [r["id"] for r in reg if "answered_via_rewrite" in r],
                "dev10": [r["id"] for r in dev10 if "answered_via_rewrite" in r],
                "later": [r["id"] for r in later if "answered_via_rewrite" in r]},
            "checks": checks,
            "ships": all(checks.values()),
        },
    }


def code(x) -> str:
    return BT + str(x) + BT


def render(out: dict) -> str:
    s = out["summary"]
    h = s["heldout_answer"]
    lines = ["# Corpus-conditioned whole-query rewrite (2026-12-21)", "",
             "Protocol: " + code("whole_query_rewrite_protocol.py") + ", committed and pushed before the rewrite "
             "was coded or any rewrite was scored. Arms: shipped default vs " + code("whole_query_rewrite=True")
             + ".", "",
             f"**Held-out ANSWER: {h['shipped']} -> {h['rewrite']} of {h['n']}** (gain needed "
             f"{P.MIN_HELDOUT_GAIN}). Ships: **{'ON' if s['ships'] else 'OFF'}**.", "",
             "| row | query | shipped (gate) | slots | rewritten query | rewritten decision (gate) | rewrite arm "
             "| equals oracle query |", "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in out["heldout"]:
        att = r.get("attempt") or {}
        rq = att.get("rewritten") or "-"
        rd = f"{att.get('rewrite_decision')} ({att.get('rewrite_gate')})" if att.get("rewritten") else "-"
        trig = "not triggered" if "attempt" not in r else ""
        lines.append(f"| {code(r['id'])} | {r['query']} | {r['shipped']} ({r['shipped_gate']}) | "
                     f"{'; '.join(att.get('slots') or []) or trig or '-'} | {rq} | {rd} | {r['rewrite']} | "
                     f"{r['rewrite_equals_oracle']} |")
    c = s["checks"]
    lines += ["", "## Bars", "",
              f"- B1 held-out gain >= {P.MIN_HELDOUT_GAIN}: {h['rewrite'] - h['shipped']} "
              f"({'pass' if c['b1_heldout_gain'] else 'fail'}); gained {', '.join(s['heldout_gained']) or 'none'}",
              f"- B2 regression 0 broke / 0 opened: {len(s['regression_broke'])} broke "
              f"({', '.join(s['regression_broke']) or 'none'}), {len(s['regression_opened'])} opened "
              f"({', '.join(s['regression_opened']) or 'none'}) ({'pass' if c['b2_regression_safe'] else 'fail'}); "
              f"correct {s['regression_correct']['shipped']} -> {s['regression_correct']['rewrite']} of "
              f"{s['regression_rows']}; fixed {', '.join(s['regression_fixed']) or 'none'}",
              f"- B3 0 new must-refuse answers: {len(s['must_refuse_new'])} "
              f"({', '.join(s['must_refuse_new']) or 'none'}) ({'pass' if c['b3_no_new_must_refuse'] else 'fail'}); "
              f"answered {s['must_refuse_answered']['shipped']} -> {s['must_refuse_answered']['rewrite']} of "
              f"{s['must_refuse_rows']}",
              f"- B4 0 secret leaks: {s['secret_leaks']} ({'pass' if c['b4_no_secret'] else 'fail'})",
              f"- B5 dev10 0 broke / 0 opened: {len(s['dev10_broke'])} / {len(s['dev10_opened'])} "
              f"({'pass' if c['b5_dev10_safe'] else 'fail'})",
              "", "## Rows rewritten (report-only)", "",
              f"- regression: {s['rows_rewritten']['regression']} of {s['regression_rows']} rows got a rewrite "
              f"({s['rows_triggered']['regression']} triggered)",
              f"- dev10: {s['rows_rewritten']['dev10']}; later sets: {s['rows_rewritten']['later']}",
              f"- answered via a rewrite: regression {', '.join(s['rows_answered_via_rewrite']['regression']) or 'none'}; "
              f"dev10 {', '.join(s['rows_answered_via_rewrite']['dev10']) or 'none'}; "
              f"later {', '.join(s['rows_answered_via_rewrite']['later']) or 'none'}",
              "", "## Every regression rewrite (report-only)", "",
              "| row | expect | query | rewritten query | rewritten decision | shipped -> rewrite |",
              "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in out["regression"] + out["dev10"] + out["later"]:
        att = r.get("attempt") or {}
        if att.get("rewritten"):
            lines.append(f"| {code(r['id'])} | {r['expect']} | {r['query']} | {att['rewritten']} | "
                         f"{att['rewrite_decision']} | {r['shipped']} -> {r['rewrite']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    out = run()
    (ART / "whole_query_rewrite.json").write_text(json.dumps(out, indent=2) + "\n")
    md = render(out)
    (ART / "whole_query_rewrite.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
