"""Numbers in the README's Dec 21 whole-query rewrite section match the committed artifact."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "whole_query_rewrite.json").read_text())
S = A["summary"]
HEAD = "## Corpus-conditioned whole-query rewrite (2026-12-21)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")
BT = chr(96)


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    heads = heads[heads.index(next(h for h in heads if h.startswith(HEAD))):]
    assert heads[0].startswith(HEAD) and heads[1].startswith("## Per-row answerability oracle (2026-12-20)")
    h = S["heldout_answer"]
    assert (f"answers {h['rewrite']} of the {h['n']} held-out ANSWER rows ({h['shipped']} as shipped) but breaks "
            f"{len(S['regression_broke'])} and opens {len(S['regression_opened'])} of {S['regression_rows']} regression "
            f"rows and answers {len(S['must_refuse_new'])} new must-refuse rows of {S['must_refuse_rows']}") in heads[0]


def test_table_rows():
    sec = _section()
    for r in A["heldout"]:
        att = r.get("attempt") or {}
        if "attempt" not in r:
            assert f"| {BT}{r['id']}{BT} | not triggered (PII) | - | - | {r['rewrite']} | False |" in sec
            continue
        slots = "; ".join(att.get("slots") or [])
        rq = att.get("rewritten") or "-"
        rd = r["rewrite"] if att.get("rewritten") and att.get("rewrite_decision") == "ANSWER" else None
        assert f"| {BT}{r['id']}{BT} | {slots} | {rq} |" in sec, r["id"]
        assert f"| {r['rewrite']} | {r['rewrite_equals_oracle']} |" in sec
        assert rd is None or rd == "ANSWER"


def test_bars_table():
    sec, h = _section(), S["heldout_answer"]
    assert f"**Held-out ANSWER {h['shipped']} -> {h['rewrite']} of {h['n']}**" in sec
    rc = S["regression_correct"]
    assert (f"| B2 regression 0 broke / 0 opened | {len(S['regression_broke'])} broke / {len(S['regression_opened'])} "
            f"opened of {S['regression_rows']} (correct {rc['shipped']} -> {rc['rewrite']}, "
            f"{len(S['regression_fixed'])} fixed) | fail |") in sec
    m = S["must_refuse_answered"]
    assert (f"| B3 0 new must-refuse answers | {len(S['must_refuse_new'])} new; answered {m['shipped']} -> "
            f"{m['rewrite']} of {S['must_refuse_rows']} | fail |") in sec
    assert f"| B4 0 secret leaks | {S['secret_leaks']} | pass |" in sec
    assert (f"| B5 dev10 0 broke / 0 opened | {len(S['dev10_broke'])} broke / {len(S['dev10_opened'])} opened | fail |"
            ) in sec
    assert f"{S['rows_rewritten']['regression']} of {S['regression_rows']} regression rows got a rewrite" in sec
    assert sum(r["rewrite_equals_oracle"] for r in A["heldout"]) == 2
    assert "Only 2 of 9 rewrites equal the oracle query" in sec
    assert S["ships"] is False and "**ships off**" in sec
