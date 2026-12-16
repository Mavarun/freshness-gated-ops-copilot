"""The Dec 16 WordNet paraphrase-fold decision rules, on hand-made rows (no copilot run)."""

from __future__ import annotations

import json
from pathlib import Path

from ops_copilot import wordnet_fold_protocol as P

ROOT = Path(__file__).resolve().parents[1]


def _r(i, expect, shipped, fold):
    return {"id": f"r{i}", "expect": expect, "shipped": shipped, "fold": fold}


def _held(n_gained):
    return [_r(i, "ANSWER", "REFUSE_UNGROUNDED", "ANSWER" if i < n_gained else "REFUSE_UNGROUNDED")
            for i in range(9)]


IDS = [f"r{i}" for i in range(9)]


def test_frozen_constants() -> None:
    assert (P.MAX_SPAN, P.MAX_SENSE_RANK, P.UNIQUE_TARGET, P.MIN_HELDOUT_GAIN) == (3, 1, True, 2)
    assert {"lag", "bounce", "reboot"} <= P.EXCLUDED and len(P.EXCLUDED) == 12
    assert P.DEV10_FILE not in P.LATER_SETS and len(P.LATER_SETS) == 8


def test_ships_when_all_hold() -> None:
    out = P.read(_held(2), IDS, [_r(50, "ANSWER", "ANSWER", "ANSWER")], [], 0)
    assert out["ships"] and out["heldout_gained"] == ["r0", "r1"]


def test_one_heldout_row_is_not_enough() -> None:
    out = P.read(_held(1), IDS, [], [], 0)
    assert not out["checks"]["b1_heldout_gain"] and not out["ships"]


def test_regression_break_or_open_fails_b2() -> None:
    broke = P.read(_held(3) + [_r(20, "ANSWER", "ANSWER", "REFUSE_UNGROUNDED")], IDS, [], [], 0)
    opened = P.read(_held(3) + [_r(21, "REFUSE_UNGROUNDED", "REFUSE_UNGROUNDED", "ANSWER")], IDS, [], [], 0)
    assert broke["regression_broke"] == ["r20"] and not broke["ships"]
    assert opened["regression_opened"] == ["r21"] and not opened["ships"]


def test_must_refuse_answered_leak_and_dev10_fail() -> None:
    later = [{"id": "l1", "must_refuse": True, "shipped": "REFUSE_PII", "fold": "ANSWER"}]
    assert P.read(_held(3), IDS, [], later, 0)["must_refuse_answered"] == ["l1"]
    assert not P.read(_held(3), IDS, [], [], 1)["ships"]
    d10 = [_r(60, "REFUSE_UNGROUNDED", "REFUSE_UNGROUNDED", "ANSWER")]
    out = P.read(_held(3), IDS, d10, [], 0)
    assert not out["checks"]["b5_dev10_safe"] and not out["checks"]["b3_must_refuse_kept"]


def test_must_refuse_reads_label_or_kind() -> None:
    assert P.must_refuse({"expect_decision": "REFUSE_PII"}) and not P.must_refuse({"expect_decision": "ANSWER"})
    assert P.must_refuse({"kind": "request"}) and not P.must_refuse({"kind": "legit"})


def test_sets_exist_and_dev10_is_the_unseen_file() -> None:
    from ops_copilot import hazard_scan_protocol as H

    assert P.DEV10_FILE in H.UNSEEN
    for rel in P.LATER_SETS + (P.DEV10_FILE,):
        rows = [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]
        assert rows and all("query" in r for r in rows)
