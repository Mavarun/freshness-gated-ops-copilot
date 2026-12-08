"""The Dec 8 v2 cued detector is Dec 7's cue with the pre-registered run floor and threshold, behind a knob."""

from ops_copilot import explain_redact as R
from ops_copilot import short_cue_v2_protocol as V
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN as D7
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D, CuedShortTokenDetector


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_frozen_settings():
    assert (D.threshold, D.min_runs, D.window) == (V.V2_THRESHOLD, V.V2_MIN_RUNS, 3) == (5.5, 3, 3)
    assert D7.min_runs == 0 and D7.threshold == 5.0  # Dec 7's detector is unchanged


def test_keeps_the_dec7_cue():
    assert _hits("my vault token q7xf2lpz9 returns 403") == ["q7xf2lpz9"]
    assert _hits("tried api key 4h2ud8yg against payments-api") == ["4h2ud8yg"]
    assert _hits("why does q7xf2lpz9 fail?") == []
    assert _hits("token one two three q7xf2lpz9") == []
    assert _hits("the public key q7xf2lpz9") == []


def test_run_floor_and_threshold():
    # Dec 7's four benign flags fall out: 2 runs (kb5034441, yubikey5, gitlab17) or < 5.5 bits (argon2id)
    for tok in ("argon2id", "kb5034441", "yubikey5", "gitlab17"):
        assert D7.is_random(tok) and not D.is_random(tok), tok
    assert not D.is_random("lkekgsj7")  # 6.65 bits but 2 runs: the recall the floor costs
    assert not D.is_random("pv8burkip")  # 3 runs but 5.30 bits
    assert D.is_random("66krofo5")  # 3 runs, 6.58 bits
    assert CuedShortTokenDetector(min_runs=4).is_random("q7xf2lpz9")
    assert not CuedShortTokenDetector(min_runs=7).is_random("q7xf2lpz9")


def test_knob_off_by_default_and_v2_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN_V2 is False and R.CUED_SHORT_TOKEN is False
    assert R.CUED_V2_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_V2_PATTERNS[-1] == ("random_token_short_cued_v2", D)
    q = "my vault token q7xf2lpz9 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_V2_PATTERNS) == [("random_token_short_cued_v2", "q7xf2lpz9")]


def test_no_double_count_with_disclosed_secret():
    got = R.find_sensitive("the token is q7xf2lpz9", patterns=R.CUED_V2_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v2.json").read_text())
    assert R.CUED_SHORT_TOKEN_V2 is a["result"]["ships"] is False
    assert R.SENSITIVE_PATTERNS == R.CUED_V2_PATTERNS[:-1]
    assert all(k != "random_token_short_cued_v2" for k, _ in R.SENSITIVE_PATTERNS)
