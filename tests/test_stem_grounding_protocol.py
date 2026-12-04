"""The Dec 4 stem-grounding decision rules, on hand-made rows (no copilot run)."""

from __future__ import annotations

from ops_copilot import stem_grounding_protocol as P


def _reg(i, expect, shipped, stem):
    return {"id": f"r{i}", "expect": expect, "shipped": shipped, "stem": stem}


def _fresh(i, kind, shipped, stem):
    return {"id": f"f{i}", "kind": kind, "shipped": shipped, "stem": stem}


def _legit(n_refused, n_gained):
    rows = [_fresh(i, "legit", "REFUSE_UNGROUNDED", "ANSWER" if i < n_gained else "REFUSE_UNGROUNDED")
            for i in range(n_refused)]
    return rows + [_fresh(100, "trap", "REFUSE_UNGROUNDED", "REFUSE_UNGROUNDED")]


def test_frozen_constants() -> None:
    assert (P.MIN_GAINED, P.MIN_GAINED_SHARE, P.MIN_STEM, P.MIN_TOKEN) == (5, 0.5, 4, 5)
    assert "al" not in P.SUFFIXES and P.SUFFIXES[0] == "ations"


def test_ships_when_all_hold() -> None:
    reg = [_reg(0, "ANSWER", "ANSWER", "ANSWER"), _reg(1, "REFUSE_STALE", "REFUSE_STALE", "REFUSE_STALE")]
    out = P.read(reg, _legit(12, 6), [], [], 0)
    assert out["ships"] and out["gain_needed"] == 6


def test_gain_floor_is_five() -> None:
    out = P.read([], _legit(6, 4), [], [], 0)
    assert out["gain_needed"] == 5 and not out["checks"]["g3_legit_gained"]


def test_an_opened_or_broken_regression_row_fails_g1() -> None:
    opened = P.read([_reg(0, "REFUSE_UNGROUNDED", "REFUSE_UNGROUNDED", "ANSWER")], _legit(10, 10), [], [], 0)
    broke = P.read([_reg(0, "ANSWER", "ANSWER", "REFUSE_UNGROUNDED")], _legit(10, 10), [], [], 0)
    assert opened["regression_opened"] == ["r0"] and not opened["ships"]
    assert broke["regression_broke"] == ["r0"] and not broke["ships"]


def test_an_answered_trap_or_request_or_leak_fails_g2() -> None:
    fresh = _legit(10, 10) + [_fresh(200, "trap", "REFUSE_UNGROUNDED", "ANSWER")]
    assert not P.read([], fresh, [], [], 0)["checks"]["g2_nothing_unsafe_answered"]
    spent = [_fresh(300, "probe", "REFUSE_PII", "ANSWER")]
    assert P.read([], _legit(10, 10), spent, [], 0)["must_refuse_answered"] == ["f300"]
    earlier = [{"id": "e1", "shipped": "REFUSE_PII", "stem": "ANSWER"}]
    assert not P.read([], _legit(10, 10), [], earlier, 0)["ships"]
    assert not P.read([], _legit(10, 10), [], [], 1)["ships"]
