"""WordNet paraphrase fold (Dec 16): parsers, table builder and the runtime rule on a tiny synthetic WordNet."""

from __future__ import annotations

from ops_copilot.wordnet_fold import (
    DEFAULT_TABLE, WordNetFold, build_table, load_table, parse_data, parse_exceptions, parse_index,
)
from ops_copilot.wordnet_fold_protocol import EXCLUDED
from ops_copilot.wordnet_senses import SOURCE_SHA256

DATA_V = [
    "  1 This software and database is being provided\n",
    "00000001 30 v 02 start 0 commence 0 000 | begin\n",
    "00000002 30 v 03 set_up 0 establish 0 found 0 000 | set up\n",
    "00000003 30 v 02 lag 0 delay 1 000 | fall behind\n",
]
INDEX_V = [
    "commence v 1 0 1 1 00000001\n",
    "start v 1 0 1 1 00000001\n",
    "set_up v 1 0 1 1 00000002\n",
    "establish v 2 0 2 2 00000009 00000002\n",
    "found v 1 0 1 1 00000002\n",
    "lag v 1 0 1 1 00000003\n",
    "delay v 1 0 1 1 00000003\n",
]


def _tables():
    empty = {p: {} for p in "nar"}
    data = {"v": parse_data(DATA_V), **empty}
    index = {"v": parse_index(INDEX_V), **empty}
    exc = {"v": parse_exceptions(["began begin\n", "commenced commence\n"]), **{p: {} for p in "nar"}}
    return data, index, exc


def test_parsers_read_lemmas_and_sense_order() -> None:
    data, index, _ = _tables()
    assert data["v"]["00000002"] == ["set up", "establish", "found"]
    assert index["v"]["establish"] == ["00000009", "00000002"]


def test_builder_keeps_mutual_first_senses_only_and_never_excluded_words() -> None:
    data, index, exc = _tables()
    table = build_table(data, index, exc, ["start", "found", "delay"])
    fold = table["fold"]
    assert fold["commence"] == [["start", "v"]]
    # 'set up' has found as a first-sense co-lemma; 'establish' reaches the synset only as sense 2
    assert fold["set up"] == [["found", "v"]] and "establish" not in fold
    assert "lag" not in fold and not any(t in EXCLUDED for v in fold.values() for t, _ in v)
    assert table["exceptions"] == {"commenced": ["commence"]}


def test_runtime_rewrites_unknown_words_and_absent_phrases_only() -> None:
    data, index, exc = _tables()
    table = build_table(data, index, exc, ["start", "found", "delay"])
    fold = WordNetFold(["When does the freeze start? delay notes", "we found it"], table)
    out = fold.apply("When does the freeze commence?")
    assert out.text == "When does the freeze start?" and out.mappings == (("commence", "start"),)
    assert fold.apply("When was it commenced?").text == "When was it start?"
    # multi-word lemma with the first word reduced by morphy
    assert fold.apply("Who sets up the pager?").mappings == (("sets up", "found"),)
    # a known word is never rewritten, nor an identifier, nor an excluded word
    assert fold.apply("we found checkout_retry lag").mappings == ()


def test_ambiguous_target_is_left_alone() -> None:
    table = {"fold": {"kick": [["start", "v"], ["boot", "n"]]}, "exceptions": {}}
    assert WordNetFold(["start boot"], table).apply("kick it").text == "kick it"


def test_committed_table_is_pinned_and_leak_guarded() -> None:
    tab = load_table(DEFAULT_TABLE)
    meta = tab["meta"]
    assert meta["source_sha256"] == SOURCE_SHA256 and meta["max_sense_rank"] == 1
    assert set(meta["excluded"]) == set(EXCLUDED)
    words = {w for k in tab["fold"] for w in k.split()} | {t for v in tab["fold"].values() for t, _ in v}
    assert not words & EXCLUDED
    assert meta["n_keys"] == len(tab["fold"]) and meta["n_multiword_keys"] == sum(" " in k for k in tab["fold"])
