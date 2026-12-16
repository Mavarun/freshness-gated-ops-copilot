"""Dec 16 post-hoc (selects nothing): the word classes reproduce offline from the committed table."""

from __future__ import annotations

import json
from pathlib import Path

from ops_copilot.corpus import Corpus
from ops_copilot.wordnet_fold import WordNetFold

ROOT = Path(__file__).resolve().parents[1]


def test_classes_reproduce_and_tally_matches() -> None:
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    from run_wordnet_fold_posthoc import classify

    art = json.loads((ROOT / "artifacts" / "wordnet_fold_posthoc.json").read_text())
    fold = WordNetFold(f"{c.title} {c.text}" for c in Corpus().chunks)
    tally: dict[str, dict[str, int]] = {}
    for r in art["rows"]:
        got = classify(r["query"], fold, None)
        assert [(w["word"], w["why"]) for w in got] == [(w["word"], w["why"]) for w in r["words"]], r["id"]
        for w in got:
            tally.setdefault(r["set"], {}).setdefault(w["why"], 0)
            tally[r["set"]][w["why"]] += 1
    assert tally == art["tally"] == {"heldout": {"no first-sense corpus synonym": 13},
                                     "dev10": {"no first-sense corpus synonym": 35}}


def test_most_unknown_words_share_no_synset_with_any_corpus_word() -> None:
    art = json.loads((ROOT / "artifacts" / "wordnet_fold_posthoc.json").read_text())
    words = [w for r in art["rows"] for w in r["words"]]
    reached = [w for w in words if w.get("nearest")]
    assert len(words) == 48 and len(reached) == 9
    assert all(max(w["nearest"]["rank"], w["nearest"]["target_rank"]) >= 2 for w in reached)
