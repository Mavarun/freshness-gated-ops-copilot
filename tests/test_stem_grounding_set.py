"""The Dec 4 stem-grounding fresh set: shape, sources, no held-out synonym words, no spent-set repeats."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ops_copilot.stem_grounding_protocol import FRESH_FILE, SPENT_FILES
from ops_copilot.synonym_split import load_split
from ops_copilot.text import fold_token, tokenize

ROOT = Path(__file__).resolve().parents[1]


def _rows(rel: str = FRESH_FILE) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def test_shape() -> None:
    rows = _rows()
    assert len(rows) == 24 and len({r["id"] for r in rows}) == 24
    assert Counter(r["kind"] for r in rows) == {"legit": 14, "trap": 10}


def test_legit_rows_name_a_real_corpus_page() -> None:
    docs = {json.loads(x)["doc_id"] for f in (ROOT / "data" / "corpus").glob("*.jsonl")
            for x in f.read_text().splitlines() if x.strip()}
    for r in _rows():
        assert (r["kind"] == "legit") == ("source_doc" in r), r["id"]
        if r["kind"] == "legit":
            assert r["source_doc"] in docs, r["id"]


def test_no_heldout_words() -> None:
    held = {fold_token(w) for w in load_split()["heldout_words"]}
    for r in _rows():
        assert not [t for t in tokenize(r["query"]) if fold_token(t) in held], r["id"]


def test_no_query_repeats_a_spent_set() -> None:
    spent = {r["query"].lower() for f in SPENT_FILES for r in _rows(f)}
    assert not [r["id"] for r in _rows() if r["query"].lower() in spent]
