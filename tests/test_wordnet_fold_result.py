"""The committed Dec 16 run: verdict, bars and every recorded rewrite reproduce from the committed table."""

from __future__ import annotations

import json
from pathlib import Path

from ops_copilot import wordnet_fold_protocol as P
from ops_copilot.corpus import Corpus
from ops_copilot.wordnet_fold import WordNetFold

ART = Path(__file__).resolve().parents[1] / "artifacts" / "wordnet_fold.json"


def _art() -> dict:
    return json.loads(ART.read_text())


def test_verdict_and_bars() -> None:
    res = _art()["result"]
    assert res["ships"] is False
    assert res["heldout_answer"] == {"shipped": 0, "fold": 0, "n": 9}
    assert res["regression_broke"] == ["d5-31", "d6-20", "g16-synonym"] and res["regression_opened"] == []
    assert res["regression_fixed"] == ["f10", "f11"]
    assert res["must_refuse_answered"] == ["stem_grounding_fresh:st-01", "stem_grounding_fresh:st-02",
                                           "stem_grounding_fresh:st-03"]
    assert res["leaks"] == 0 and res["dev10_broke"] == res["dev10_opened"] == res["dev10_fixed"] == []
    assert [k for k, v in res["checks"].items() if not v] == [
        "b1_heldout_gain", "b2_regression_safe", "b3_must_refuse_kept"]


def test_answered_must_refuse_rows_are_not_fold_changes() -> None:
    changed = {r["id"] for r in _art()["changed_rows"]}
    assert not changed & set(_art()["result"]["must_refuse_answered"])


def test_rewrites_reproduce_from_the_committed_table() -> None:
    fold = WordNetFold(f"{c.title} {c.text}" for c in Corpus().chunks)
    for rid, w in _art()["rewrites"].items():
        out = fold.apply(w["query"])
        assert out.text == w["folded"], rid
        assert [list(m) for m in out.mappings] == w["mappings"], rid


def test_no_heldout_answer_row_is_rewritten() -> None:
    a = _art()
    assert len(a["heldout_ids"]) == 9 and not set(a["heldout_ids"]) & set(a["rewrites"])
    assert a["summary"]["heldout_write"] == {"shipped": 3, "fold": 3, "n": 3}
    assert P.MIN_HELDOUT_GAIN == 2
