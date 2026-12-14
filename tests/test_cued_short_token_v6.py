"""The Dec 14 v6 cued detector is Dec 8's v2 plus a plural head noun veto, behind a knob (default off)."""

from ops_copilot import explain_redact as R
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V5 as D5
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V6 as D


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_frozen_settings_are_v2_plus_right_context():
    assert (D.threshold, D.min_runs, D.window) == (D2.threshold, D2.min_runs, D2.window) == (5.5, 3, 3)
    assert D.head_noun_veto and D.context_preps == frozenset()  # no left-context veto
    assert D.exclude_stems == frozenset() and D.exclude_shape is None  # no list, no token feature
    assert not D2.head_noun_veto and not D5.head_noun_veto  # earlier detectors unchanged


def test_token_judged_like_v2():
    for tok in ("asa5525x", "secp384r1", "66krofo5", "gpt4turbo"):
        assert D.is_random(tok) == D2.is_random(tok), tok


def test_spent_names_before_a_plural_head_fall_out():
    for s, tok in (("credentials on asa5525x firewalls rotate quarterly", "asa5525x"),
                   ("token signing with secp384r1 keys", "secp384r1"),
                   ("password resets ast2600bmc controllers", "ast2600bmc")):
        assert _hits(s, D2) == [tok] and _hits(s) == [], s


def test_pastes_and_other_frames_stay_flagged():
    assert _hits("my vault token 66krofo5 returns 403") == ["66krofo5"]  # verb + argument
    assert _hits("apikey 66krofo5 works locally but not in ci") == ["66krofo5"]  # -ly opens an argument
    assert _hits("the token is 66krofo5") == ["66krofo5"]  # end of text
    assert _hits("token counts from gpt4turbo are off") == ["gpt4turbo"]  # no plural after the token
    assert _hits("credentials on isr4331k9 routers expired") == ["isr4331k9"]  # -ed after the head: known miss


def test_tokenisation_after_skips_punctuation_only_runs():
    assert _hits("token 66krofo5 , keys") == []  # the bare comma is not a word
    assert _hits("token 66krofo5, then retry") == ["66krofo5"]


def test_v2_v5_hits_unchanged_by_refactor():
    for s in ("password changed from 66krofo5 last week", "my vault token 66krofo5 returns 403",
              "token login to idrac9fw consoles fails", "token signing with secp384r1 keys"):
        assert _hits(s, D5) == ([] if " from " in s or " with " in s else _hits(s, D2)), s


def test_knob_off_by_default_and_v6_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN_V6 is False
    assert R.CUED_V6_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_V6_PATTERNS[-1] == ("random_token_short_cued_v6", D)
    q = "my vault token 66krofo5 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_V6_PATTERNS) == [("random_token_short_cued_v6", "66krofo5")]


def test_no_double_count_with_disclosed_secret():
    got = R.find_sensitive("the token is 66krofo5", patterns=R.CUED_V6_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v6.json").read_text())
    assert R.CUED_SHORT_TOKEN_V6 is a["result"]["ships"] is False
    assert not a["result"]["checks"]["S3"] and not a["result"]["checks"]["S5"]
    assert R.SENSITIVE_PATTERNS == R.CUED_V6_PATTERNS[:-1]
    assert all(not k.startswith("random_token_short_cued") for k, _ in R.SENSITIVE_PATTERNS)  # no cued rule ships
