"""The Dec 9 v3 cued detector is Dec 8's v2 plus the known-name-stem exclusion, behind a knob (default off)."""

from ops_copilot import explain_redact as R
from ops_copilot.name_stems import name_stems
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V3 as D, CuedShortTokenDetector, cued_v3


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_frozen_settings_are_v2_plus_stems():
    assert (D.threshold, D.min_runs, D.window) == (D2.threshold, D2.min_runs, D2.window) == (5.5, 3, 3)
    assert D.exclude_stems == name_stems() and len(D.exclude_stems) == 312
    assert D2.exclude_stems == frozenset()  # Dec 8's detector is unchanged
    assert cued_v3(include_spent=False).exclude_stems == name_stems(include_spent=False)


def test_dec8_flags_fall_out_by_stem():
    for tok in ("asa5525x", "pbkdf2hmac", "secp384r1", "secp521r1", "llama370b", "gpt4turbo"):
        assert D2.is_random(tok) and not D.is_random(tok), tok


def test_whole_leading_run_not_prefix():
    assert "secp" in D.exclude_stems
    det = CuedShortTokenDetector(threshold=0.0, min_runs=3, exclude_stems=frozenset({"secp"}))
    assert not det.is_random("secp384r1")
    assert det.is_random("secpx384r1")  # leading run "secpx" is not "secp"
    assert det.is_random("9secp84r1")  # no leading letters: never excluded


def test_keeps_v2_hits_on_random_tokens():
    assert _hits("my vault token 66krofo5 returns 403") == ["66krofo5"]
    assert _hits("why does 66krofo5 fail?") == []


def test_knob_off_by_default_and_v3_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN_V3 is False and R.CUED_SHORT_TOKEN_V2 is False and R.CUED_SHORT_TOKEN is False
    assert R.CUED_V3_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_V3_PATTERNS[-1] == ("random_token_short_cued_v3", D)
    q = "my vault token 66krofo5 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_V3_PATTERNS) == [("random_token_short_cued_v3", "66krofo5")]


def test_no_double_count_with_disclosed_secret():
    got = R.find_sensitive("the token is 66krofo5", patterns=R.CUED_V3_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v3.json").read_text())
    assert R.CUED_SHORT_TOKEN_V3 is a["result"]["ships"] is False
    assert R.SENSITIVE_PATTERNS == R.CUED_V3_PATTERNS[:-1]
    assert all(k != "random_token_short_cued_v3" for k, _ in R.SENSITIVE_PATTERNS)
