"""The committed Dec 17 surface-form fold run: the artifact agrees with the protocol and the fold."""

from __future__ import annotations

import json
from pathlib import Path

from ops_copilot import subword_fold_protocol as P
from ops_copilot.pipeline import Copilot
from ops_copilot.subword_fold import SubwordFold

ART = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "subword_fold.json").read_text())


def test_verdict_and_bars() -> None:
    r = ART["result"]
    assert r["heldout_answer"] == {"shipped": 0, "fold": 0, "n": 9}
    assert r["regression_broke"] == ["d4-21", "g21-synonym"] and r["regression_opened"] == []
    assert r["must_refuse_new"] == [] and len(r["must_refuse_answered"]) == 3 and r["n_must_refuse"] == 139
    assert r["leaks"] == 0 and r["dev10_broke"] == [] and r["dev10_opened"] == []
    assert r["checks"] == {"b1_heldout_gain": False, "b2_regression_safe": False, "b3_no_new_must_refuse": True,
                           "b4_no_secret": True, "b5_dev10_safe": True}
    assert r["ships"] is False


def test_summary_counts() -> None:
    s = ART["summary"]
    assert s["shipped"]["regression_correct"] == 510 and s["fold"]["regression_correct"] == 508
    assert s["rows_rewritten"] == {"regression": 13, "dev10": 0, "later": 6, "heldout_answer": 1}
    assert s["mappings_by_rule"] == {"abbreviation": 7, "join": 9, "split": 3}
    p = ART["pairs"]
    assert (len(p["dev_pairs"]["right"]), len(p["dev_pairs"]["elsewhere"])) == (2, 1)
    assert (len(p["heldout_pairs"]["right"]), len(p["heldout_pairs"]["elsewhere"])) == (0, 3)


def test_committed_rewrites_reproduce() -> None:
    texts = [f"{c.title} {c.text}" for c in Copilot().corpus.chunks]
    fold = SubwordFold(texts)
    for w in ART["rewrites"].values():
        got = fold.apply(w["query"])
        assert got.text == w["folded"] and [list(m) for m in got.mappings] == w["mappings"]
