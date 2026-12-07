"""The cued 8-11 character detector follows the frozen Dec 7 rule and ships behind a knob."""

from ops_copilot import explain_redact as R
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN as D, CuedShortTokenDetector, default_model


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_flags_token_after_credential_word():
    assert _hits("my vault token q7xf2lpz9 returns 403") == ["q7xf2lpz9"]
    assert _hits("Bearer Q7XF2LPZ9 rejected") == ["Q7XF2LPZ9"]
    assert _hits("tried api key 4h2ud8yg against payments-api") == ["4h2ud8yg"]
    assert _hits("the token for ci, q7xf2lpz9, expired") == ["q7xf2lpz9"]


def test_needs_the_cue_in_the_window():
    assert _hits("why does q7xf2lpz9 fail?") == []
    assert _hits("q7xf2lpz9 is my token") == []  # cue after the token does not count
    assert _hits("token one two three q7xf2lpz9") == []  # 4 tokens back: outside the window
    assert _hits("the public key q7xf2lpz9") == []  # key alone is not a cue
    assert _hits("source code q7xf2lpz9") == []
    assert _hits("token one two three q7xf2lpz9", CuedShortTokenDetector(window=4)) == ["q7xf2lpz9"]


def test_shape_and_score_without_run_floor():
    # few letter/digit runs: the Dec 6 run floor dropped these, the cued rule keeps them on score
    from ops_copilot.secret_entropy import SHORT_RANDOM_TOKEN

    for tok in ("pv8burkip", "lkekgsj7", "66krofo5"):  # Dec 6 misses (2-3 runs)
        assert D.is_random(tok) and not SHORT_RANDOM_TOKEN.is_random(tok), tok
    for tok in ("postgres", "0x7fffffff", "1920x1080", "12345678", "a1b2c3d4e5f6g7"):
        assert not D.is_random(tok), tok
    m = default_model()
    assert not CuedShortTokenDetector(threshold=m.bits_per_char("q7xf2lpz9") + 0.01).is_random("q7xf2lpz9")


def test_knob_off_by_default_and_cued_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN is False
    assert R.CUED_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_PATTERNS[-1] == ("random_token_short_cued", D)
    q = "my vault token q7xf2lpz9 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_PATTERNS) == [("random_token_short_cued", "q7xf2lpz9")]


def test_no_double_count_with_disclosed_secret():
    # "token is X" is already the disclosed-secret pattern; the cued backstop does not add a second span
    got = R.find_sensitive("the token is q7xf2lpz9", patterns=R.CUED_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue.json").read_text())
    assert R.CUED_SHORT_TOKEN is a["result"]["ships"] is False
    assert R.SENSITIVE_PATTERNS == R.CUED_PATTERNS[:-1]
    assert all(k != "random_token_short_cued" for k, _ in R.SENSITIVE_PATTERNS)
