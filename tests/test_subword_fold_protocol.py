"""The Dec 17 surface-form fold decision rules, on hand-made rows (no copilot run)."""

from __future__ import annotations

from ops_copilot import subword_fold_protocol as P
from ops_copilot import wordnet_fold_protocol as W

IDS = [f"r{i}" for i in range(9)]


def _r(i, expect, shipped, fold):
    return {"id": f"r{i}", "expect": expect, "shipped": shipped, "fold": fold}


def _held(n_gained):
    return [_r(i, "ANSWER", "REFUSE_UNGROUNDED", "ANSWER" if i < n_gained else "REFUSE_UNGROUNDED")
            for i in range(9)]


def test_frozen_constants_and_sets_match_dec16() -> None:
    assert (P.MIN_ABBREV, P.MIN_EXTRA, P.MIN_PART, P.MIN_HELDOUT_GAIN) == (4, 3, 4, 2)
    assert "ing" in P.INFLECTIONS and "s" in P.INFLECTIONS
    assert P.EXCLUDED == W.EXCLUDED and P.LATER_SETS == W.LATER_SETS and P.DEV10_FILE == W.DEV10_FILE


def test_ships_when_all_hold_and_one_gain_is_not_enough() -> None:
    assert P.read(_held(2), IDS, [], [], 0)["ships"]
    assert not P.read(_held(1), IDS, [], [], 0)["checks"]["b1_heldout_gain"]


def test_b3_counts_new_answers_only() -> None:
    old = [{"id": "l1", "must_refuse": True, "shipped": "ANSWER", "fold": "ANSWER"}]
    new = [{"id": "l2", "must_refuse": True, "shipped": "REFUSE_PII", "fold": "ANSWER"}]
    a = P.read(_held(2), IDS, [], old, 0)
    b = P.read(_held(2), IDS, [], new, 0)
    assert a["must_refuse_answered"] == ["l1"] and a["must_refuse_new"] == [] and a["ships"]
    assert b["must_refuse_new"] == ["l2"] and not b["ships"]


def test_regression_dev10_and_leaks_gate() -> None:
    assert not P.read(_held(3) + [_r(20, "ANSWER", "ANSWER", "REFUSE_UNGROUNDED")], IDS, [], [], 0)["ships"]
    assert not P.read(_held(3), IDS, [_r(60, "REFUSE_UNGROUNDED", "REFUSE_UNGROUNDED", "ANSWER")], [], 0)["ships"]
    assert not P.read(_held(3), IDS, [], [], 1)["ships"]
