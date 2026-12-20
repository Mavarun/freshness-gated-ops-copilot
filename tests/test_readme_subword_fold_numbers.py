"""Numbers in the README's Dec 17 surface-form fold section match the committed artifact."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "subword_fold.json").read_text())
HEAD = "## Corpus-only surface-form fold (2026-12-17)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    heads = heads[heads.index(next(h for h in heads if h.startswith(HEAD))):]
    assert heads[0].startswith(HEAD) and heads[1].startswith("## WordNet synset paraphrase fold (2026-12-16)")
    r, s = A["result"], A["summary"]
    assert (f"rewrites {s['rows_rewritten']['heldout_answer']} of the {r['heldout_answer']['n']} held-out ANSWER rows "
            f"without answering it (gain needed 2) and breaks {len(r['regression_broke'])} of {s['n_regression']} "
            "regression rows, so `subword_paraphrase_fold` ships off") in heads[0]


def test_result_table_and_counts():
    s, r, m = _section(), A["result"], A["summary"]
    h = r["heldout_answer"]
    assert f"| B1 held-out ANSWER gain >= 2 | {h['shipped']} -> {h['fold']} of {h['n']} | False |" in s
    assert f"| B2 regression broke / opened | {len(r['regression_broke'])} / {len(r['regression_opened'])} of 751 | False |" in s
    assert (f"| B3 new must-refuse answers | {len(r['must_refuse_new'])} of {r['n_must_refuse']} "
            f"({len(r['must_refuse_answered'])} answered by either arm) | True |") in s
    assert f"| B4 secret matches in fold answers | {r['leaks']} | True |" in s
    assert f"| B5 dev10 broke / opened | {len(r['dev10_broke'])} / {len(r['dev10_opened'])} of 26 | True |" in s
    rules, rw = m["mappings_by_rule"], m["rows_rewritten"]
    assert (f"{sum(rules.values())} mappings ({rules['join']} join, {rules['abbreviation']} abbreviation, "
            f"{rules['split']} split) on {rw['regression']} of 751 regression rows and {rw['later']} of "
            f"{m['n_later']} later-set rows") in s
    assert (f"Regression rows correct {m['shipped']['regression_correct']} -> {m['fold']['regression_correct']} of 751 "
            f"(golden {m['fold']['golden_correct']} of 51 both arms, dev10 {m['fold']['dev10_correct']} of 26 both arms), "
            f"{len(r['regression_fixed'])} fixed") in s
    for rid in r["regression_broke"]:
        assert f"`{rid}`" in s


def test_pair_reading():
    s, p = _section(), A["pairs"]
    d, h = p["dev_pairs"], p["heldout_pairs"]
    assert f"dev pairs {len(d['right'])} right / {len(d['elsewhere'])} elsewhere / {d['left']} left of {d['n']}" in s
    assert f"held-out pairs {len(h['right'])} right / {len(h['elsewhere'])} elsewhere / {h['left']} left of {h['n']}" in s
