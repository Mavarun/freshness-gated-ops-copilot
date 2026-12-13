"""The Dec 13 v5 cued detector is Dec 8's v2 plus a preposition-context veto, behind a knob (default off)."""

from ops_copilot import explain_redact as R
from ops_copilot import short_cue_v5_protocol as V
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V5 as D


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_frozen_settings_are_v2_plus_context():
    assert (D.threshold, D.min_runs, D.window) == (D2.threshold, D2.min_runs, D2.window) == (5.5, 3, 3)
    assert D.context_preps == V.CONTEXT_PREPS and "to" not in D.context_preps
    assert D.exclude_stems == frozenset() and D.exclude_shape is None  # no list, no token feature
    assert D2.context_preps == frozenset()  # Dec 8's detector is unchanged


def test_token_judged_like_v2():
    for tok in ("asa5525x", "secp384r1", "66krofo5", "gpt4turbo"):
        assert D.is_random(tok) == D2.is_random(tok), tok


def test_spent_names_after_a_preposition_fall_out():
    for s, tok in (("credentials on asa5525x firewalls rotate quarterly", "asa5525x"),
                   ("token signing with secp384r1 keys", "secp384r1"), ("token counts from gpt4turbo are off", "gpt4turbo"),
                   ("token exchange using x25519kem keys", "x25519kem")):
        assert _hits(s, D2) == [tok] and _hits(s) == [], s


def test_to_and_other_frames_stay_flagged():
    assert _hits("token login to idrac9fw consoles fails") == ["idrac9fw"]  # 'to' is not a context word
    assert _hits("reset the password to 66krofo5 now") == ["66krofo5"]
    assert _hits("my vault token 66krofo5 returns 403") == ["66krofo5"]
    assert _hits("password changed from 66krofo5 last week") == []  # the known cost on pastes


def test_knob_off_by_default_and_v5_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN_V5 is False
    assert R.CUED_V5_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_V5_PATTERNS[-1] == ("random_token_short_cued_v5", D)
    q = "my vault token 66krofo5 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_V5_PATTERNS) == [("random_token_short_cued_v5", "66krofo5")]


def test_no_double_count_with_disclosed_secret():
    got = R.find_sensitive("the token is 66krofo5", patterns=R.CUED_V5_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v5.json").read_text())
    assert R.CUED_SHORT_TOKEN_V5 is a["result"]["ships"] is False
    assert not a["result"]["checks"]["S3"] and not a["result"]["checks"]["S5"]
    assert R.SENSITIVE_PATTERNS == R.CUED_V5_PATTERNS[:-1]
    assert all(k != "random_token_short_cued_v5" for k, _ in R.SENSITIVE_PATTERNS)
