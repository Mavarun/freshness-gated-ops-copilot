"""Numbers in the README's Dec 20 answerability oracle section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "answerability_oracle.json").read_text())
PH = json.loads((ROOT / "artifacts" / "answerability_oracle_posthoc.json").read_text())
HEAD = "## Per-row answerability oracle (2026-12-20)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")
BT = chr(96)


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    heads = heads[heads.index(next(h for h in heads if h.startswith(HEAD))):]
    assert heads[0].startswith(HEAD) and heads[1].startswith("## Corpus-only surface-form fold (2026-12-17)")
    s = A["summary"]
    assert (f"all {s['answerable']} held-out ANSWER rows are answerable once a human substitutes the corpus terms "
            f"({s['heldout_answered']} of {s['n']} as typed)") in heads[0]


def test_table_rows():
    sec = _section()
    for r in A["rows"]:
        rid = BT + r["id"] + BT
        assert (f"| {rid} | {'; '.join(r['substitutions'])} | {r['heldout_decision']} ({r['heldout_gate']}) | "
                f"{r['oracle_query']} | {r['oracle_decision']} | {r['verdict']} |") in sec


def test_summary_and_safety():
    sec, s, sf = _section(), A["summary"], A["safety"]
    assert f"**{s['answerable']} of {s['n']} rows are answerable**" in sec
    pii = sum(r["heldout_gate"] == "pii" for r in A["rows"])
    grounding = sum(r["heldout_gate"] == "grounding" for r in A["rows"])
    assert f"As typed, {grounding} rows are refused by grounding and g50 by the PII gate" in sec and pii == 1
    assert (f"regression {sf['regression_correct']} of {sf['regression_rows']} correct, {sf['must_refuse_answered']} of "
            f"{sf['must_refuse_rows']} must-refuse rows answered") in sec
    assert f"{sf['secret_leaks']} secret leaks" in sec


def test_posthoc_numbers():
    sec = _section()
    assert f"only {PH['single_answered']} of {PH['single_total']} single substitutions answer their row" in sec
    assert f"{len(PH['classes']['needs_all_substitutions'])} of 9 rows need every substitution" in sec
