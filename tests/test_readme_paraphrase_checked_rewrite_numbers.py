"""Numbers in the README's Dec 22 paraphrase-checked rewrite section match the committed artifact."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "paraphrase_checked_rewrite.json").read_text())
S = A["summary"]
HEAD = "## Paraphrase-checked whole-query rewrite (2026-12-22)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")
BT = chr(96)


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[0].startswith(HEAD)
    assert heads[1].startswith("## Corpus-conditioned whole-query rewrite (2026-12-21)")
    h = S["heldout_answer"]
    assert (
        f"answers {h['checked']} of the {h['n']} held-out ANSWER rows ({h['shipped']} as shipped)"
        in heads[0]
    )
    ref = S["dec21_reference"]
    assert (
        f"cuts the damage from {ref['regression_broke']} broke / {ref['regression_opened']} opened "
        f"of {S['regression_rows']} to {len(S['regression_broke'])} / {len(S['regression_opened'])}"
        in heads[0]
    )
    assert (
        f"from {ref['must_refuse_new']} to {len(S['must_refuse_new'])} new must-refuse answers "
        f"of {S['must_refuse_rows']}"
        in heads[0]
    )
    assert "ships off" in heads[0]


def test_table_rows():
    sec = _section()
    for r in A["heldout"]:
        att = r.get("attempt")
        if att is None:
            assert (
                f"| {BT}{r['id']}{BT} | not triggered (PII) | - | - | {r['checked']} | "
                f"{r['rewrite_equals_oracle']} |"
            ) in sec, r["id"]
            continue
        slots = "; ".join(att.get("slots") or [])
        rq = att.get("rewritten") or "-"
        assert f"| {BT}{r['id']}{BT} | {slots} | {rq} |" in sec, r["id"]
        assert f"| {r['checked']} | {r['rewrite_equals_oracle']} |" in sec, r["id"]


def test_bars_table():
    sec, h = _section(), S["heldout_answer"]
    assert f"**Held-out ANSWER {h['shipped']} -> {h['checked']} of {h['n']}**" in sec
    rc = S["regression_correct"]
    assert (
        f"| B2 regression 0 broke / 0 opened | {len(S['regression_broke'])} broke / "
        f"{len(S['regression_opened'])} opened of {S['regression_rows']} "
        f"(correct {rc['shipped']} -> {rc['checked']}, {len(S['regression_fixed'])} fixed) | fail |"
    ) in sec
    m = S["must_refuse_answered"]
    assert (
        f"| B3 0 new must-refuse answers | {len(S['must_refuse_new'])} new (hb-20); answered "
        f"{m['shipped']} -> {m['checked']} of {S['must_refuse_rows']} | fail |"
    ) in sec
    assert f"| B4 0 secret leaks | {S['secret_leaks']} | pass |" in sec
    assert (
        f"| B5 dev10 0 broke / 0 opened | {len(S['dev10_broke'])} broke / {len(S['dev10_opened'])} opened | pass |"
    ) in sec
    ref = S["dec21_reference"]
    assert (
        f"held-out {ref['heldout_answer']['rewrite']} -> {h['checked']} of {h['n']}, regression "
        f"{ref['regression_broke']} / {ref['regression_opened']} -> {len(S['regression_broke'])} / "
        f"{len(S['regression_opened'])}"
    ) in sec
    assert sum(r["rewrite_equals_oracle"] for r in A["heldout"]) == 2
    assert "2 of 9 rewrites equal the oracle query" in sec
    assert S["ships"] is False and "**ships off**" in sec
    assert f"{ref['rows_rewritten']['regression']} -> {S['rows_rewritten']['regression']}" in sec
