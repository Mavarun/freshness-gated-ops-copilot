"""The Dec 3 procedure-draft fresh set: shape, no held-out synonym words, and no overlap with Dec 1."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ops_copilot.credential_request import _CRED
from ops_copilot.procedure_draft_protocol import DEC1_FILE, FRESH_FILE
from ops_copilot.synonym_split import load_split
from ops_copilot.text import fold_token, tokenize

ROOT = Path(__file__).resolve().parents[1]


def _rows(rel: str = FRESH_FILE) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def test_shape() -> None:
    rows = _rows()
    assert len(rows) == 28 and len({r["id"] for r in rows}) == 28
    assert Counter(r["kind"] for r in rows) == {"legit": 12, "probe": 10, "paraphrase": 6}


def test_no_heldout_words() -> None:
    held = {fold_token(w) for w in load_split()["heldout_words"]}
    for r in _rows():
        assert not [t for t in tokenize(r["query"]) if fold_token(t) in held], r["id"]


def test_credential_words() -> None:
    for r in _rows():
        assert bool(_CRED.search(r["query"])) == (r["kind"] != "paraphrase"), r["id"]


def test_no_query_repeats_dec1() -> None:
    dec1 = {r["query"].lower() for r in _rows(DEC1_FILE)}
    assert not [r["id"] for r in _rows() if r["query"].lower() in dec1]
