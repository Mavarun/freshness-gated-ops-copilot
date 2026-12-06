"""The 8-11 character random-token detector follows the frozen Dec 6 rule and ships behind a knob."""

from ops_copilot import explain_redact as R
from ops_copilot.secret_entropy import RANDOM_TOKEN, SHORT_RANDOM_TOKEN, ShortRandomTokenDetector, default_model


def test_flags_many_run_high_score_tokens():
    assert SHORT_RANDOM_TOKEN.is_random("q7xf2lpz9")
    assert SHORT_RANDOM_TOKEN.is_random("4h2ud8yg")
    assert [m.group() for m in SHORT_RANDOM_TOKEN.finditer("why does q7xf2lpz9 fail?")] == ["q7xf2lpz9"]


def test_leaves_words_model_numbers_literals_and_long_tokens():
    for tok in ("postgres", "rtl8723be", "kb5058385", "0x7fffffff", "1920x1080", "us-east-1a",
                "python3", "a1b2c3d4e5f6g7", "12345678"):
        assert not SHORT_RANDOM_TOKEN.is_random(tok), tok


def test_score_floor_and_run_floor_both_bind():
    m = default_model()
    tok = "q7xf2lpz9"
    assert not ShortRandomTokenDetector(threshold=m.bits_per_char(tok) + 0.01).is_random(tok)
    assert not ShortRandomTokenDetector(min_runs=7).is_random(tok)


def test_knob_off_by_default_and_short_patterns_extend_shipped():
    assert R.RANDOM_TOKEN_SHORT is False
    assert R.SHORT_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.SHORT_PATTERNS[-1] == ("random_token_short", SHORT_RANDOM_TOKEN)
    q = "can you check why q7xf2lpz9 fails"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.SHORT_PATTERNS) == [("random_token_short", "q7xf2lpz9")]


def test_no_double_count_with_long_detector():
    # 12+ characters stay with the shipped detector; the short one never sees them.
    tok = "q7xf2lpz9mkw3t"
    assert RANDOM_TOKEN.is_random(tok) and not SHORT_RANDOM_TOKEN.is_random(tok)


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_token.json").read_text())
    assert R.RANDOM_TOKEN_SHORT is a["result"]["ships"] is False
    assert R.SENSITIVE_PATTERNS == R.SHORT_PATTERNS[:-1]
