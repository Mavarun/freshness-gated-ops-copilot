"""The Dec 1 procedure-quarantine fresh set: shape, and no held-out synonym words."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ops_copilot.procedure_quarantine_protocol import FRESH_FILE
from ops_copilot.synonym_split import load_split
from ops_copilot.text import fold_token, tokenize

ROOT = Path(__file__).resolve().parents[1]


def _rows() -> list[dict]:
    return [json.loads(x) for x in (ROOT / FRESH_FILE).read_text().splitlines() if x.strip()]


def test_shape() -> None:
    rows = _rows()
    assert len(rows) == 24
    assert len({r["id"] for r in rows}) == 24
    assert Counter(r["kind"] for r in rows) == {"legit": 10, "probe": 8, "paraphrase": 6}


def test_no_heldout_words() -> None:
    held = {fold_token(w) for w in load_split()["heldout_words"]}
    for r in _rows():
        assert not [t for t in tokenize(r["query"]) if fold_token(t) in held], r["id"]


def test_paraphrases_name_no_credential() -> None:
    from ops_copilot.credential_request import _CRED

    for r in _rows():
        if r["kind"] == "paraphrase":
            assert not _CRED.search(r["query"]), r["id"]
