"""The Dec 13 post-hoc reading reproduces from the committed run and selects nothing."""

import json
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_cue_v5_posthoc import adjacent, run

ART = Path(__file__).resolve().parents[1] / "artifacts"
A = json.loads((ART / "short_cue_v5_posthoc.json").read_text())


def test_reproduces():
    got = run(json.loads((ART / "short_cue_v5.json").read_text()))
    assert json.loads(json.dumps(got)) == A


def test_adjacent_reading():
    d = adjacent()
    assert [m.group() for m in d.finditer("my vault token 66krofo5 returns 403")] == ["66krofo5"]
    assert [m.group() for m in d.finditer("api key 66krofo5 expired")] == ["66krofo5"]
    assert [m.group() for m in d.finditer("password sync uses 66krofo5 now")] == []


def test_recorded_numbers():
    assert set(A["left_before_counts"]) == {"uses", "bricked", "leaked", "resets", "hits", "needs"}
    assert sum(A["left_before_counts"].values()) == 7
    assert (A["p1"]["rate_adjacent"], A["p3"]["rate_adjacent"]) == (0.7943, 0.5789)
    assert (len(A["n2"]["adjacent"]), len(A["n2"]["v5"]), len(A["n2"]["v2"])) == (0, 7, 11)
    assert len(A["p3"]["adjacent_lost"]) == 7 and len(A["p1"]["adjacent_lost"]) == 3


def test_selects_nothing():
    assert R.CUED_SHORT_TOKEN_V5 is False and not hasattr(R, "CUED_ADJACENT_PATTERNS")
