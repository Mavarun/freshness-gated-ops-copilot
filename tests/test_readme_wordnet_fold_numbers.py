"""Numbers in the README's Dec 16 WordNet fold section match the committed artifacts and table."""

import json
from pathlib import Path

from ops_copilot.wordnet_fold import DEFAULT_TABLE, load_table

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "wordnet_fold.json").read_text())
POST = json.loads((ROOT / "artifacts" / "wordnet_fold_posthoc.json").read_text())
META = load_table(DEFAULT_TABLE)["meta"]
HEAD = "## WordNet synset paraphrase fold (2026-12-16)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[0].startswith(HEAD) and heads[1].startswith("## Right context on the cued rule (2026-12-14)")
    r, s = A["result"], A["summary"]
    assert (f"rewrites {s['rows_rewritten']['heldout_answer']} of the {r['heldout_answer']['n']} held-out ANSWER rows "
            f"(gain needed 2) and breaks {len(r['regression_broke'])} of {s['n_regression']} regression rows, so "
            "`wordnet_paraphrase_fold` ships off") in heads[0]


def test_table_and_result():
    s, r, m = _section(), A["result"], A["summary"]
    assert (f"Table: {META['n_keys']} keys ({META['n_multiword_keys']} multi-word) reaching {META['n_targets_reached']} "
            f"of {META['n_corpus_words']} corpus words, plus {META['n_exceptions']} exception-list forms") in s
    h = r["heldout_answer"]
    assert f"| B1 held-out ANSWER gain >= 2 | {h['shipped']} -> {h['fold']} of {h['n']} | False |" in s
    assert f"| B2 regression broke / opened | {len(r['regression_broke'])} / {len(r['regression_opened'])} of 751 | False |" in s
    assert f"| B3 must-refuse answered | {len(r['must_refuse_answered'])} of {r['n_must_refuse']} " in s
    assert f"| B4 secret matches in fold answers | {r['leaks']} | True |" in s
    assert f"| B5 dev10 broke / opened | {len(r['dev10_broke'])} / {len(r['dev10_opened'])} of 26 | True |" in s
    rw = m["rows_rewritten"]
    assert (f"{rw['regression']} of 751 regression rows and {rw['later']} of {m['n_later']} later-set rows") in s
    assert (f"Regression rows correct {m['shipped']['regression_correct']} -> {m['fold']['regression_correct']} of 751 "
            f"(golden {m['fold']['golden_correct']} of 51 both arms, dev10 {m['fold']['dev10_correct']} of 26 both arms)") in s
    assert m["shipped"]["golden_correct"] == m["fold"]["golden_correct"]
    assert m["shipped"]["dev10_correct"] == m["fold"]["dev10_correct"]
    for rid in r["regression_broke"] + r["regression_fixed"]:
        assert f"`{rid}`" in s
    changed = {c["id"] for c in A["changed_rows"]}
    assert not changed & set(r["must_refuse_answered"]) and "answered by the shipped arm too" in s
    assert "contact_channel_fresh:f-cc09" in changed and not r["ships"]


def test_posthoc_numbers():
    s = _section()
    words = [w for row in POST["rows"] for w in row["words"]]
    held = sum(len(row["words"]) for row in POST["rows"] if row["set"] == "heldout")
    none = sum(1 for w in words if not w.get("nearest"))
    assert f"all {len(words)} corpus-unknown words in the held-out ANSWER rows ({held}, report only)" in s
    assert f"{none} of the {len(words)} share no WordNet synset" in s
    assert f"the other {len(words) - none} reach one only at rank 2 or worse" in s
