"""The Dec 14 post-hoc / series close-out artifact reproduces and its readings hold."""

import json
from pathlib import Path

from ops_copilot import short_cue_series_posthoc as S

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_series_posthoc.json").read_text())


def test_artifact_reproduces():
    assert json.loads(json.dumps(S.run())) == A


def test_six_fresh_sets_all_failed():
    rows = A["series"]
    assert [r["date"][-5:] for r in rows] == ["12-07", "12-08", "12-09", "12-10", "12-13", "12-14"]
    assert all(r["changed"] > r["budget"] and r["ships"] is False for r in rows)
    assert [r["changed"] for r in rows] == [4, 6, 10, 16, 7, 10]


def test_both_contexts_still_fail_the_bars():
    d14 = A["both_contexts"]["dec14"]
    assert d14["benign_changed"]["both"] == 7 > 3  # Dec 14 S3 budget
    assert d14["recall"]["v2"] - d14["recall"]["both"] > 0.05  # Dec 14 S5 allowance
    d13 = A["both_contexts"]["dec13"]
    assert d13["benign_changed"]["both"] <= 3 and d13["recall"]["v2"] - d13["recall"]["both"] > 0.05


def test_blind_spot_is_verb_before_singular_after():
    bs = A["blind_spot"]
    assert (bs["n_sentences"], bs["n_v2_flags"], bs["n_left_by_both"]) == (340, 65, 8)
    assert set(bs["word_before"]) == {"uses", "hit", "broke", "bricked", "needs"}
