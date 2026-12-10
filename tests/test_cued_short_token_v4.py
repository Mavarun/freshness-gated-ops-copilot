"""The Dec 10 v4 cued detector is Dec 8's v2 plus the version-shape exclusion, behind a knob (default off)."""

from ops_copilot import explain_redact as R
from ops_copilot import short_cue_v4_protocol as V
from ops_copilot.name_stems import name_stems
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V4 as D, CuedShortTokenDetector, cued_v4


def _hits(text, det=D):
    return [m.group() for m in det.finditer(text)]


def test_frozen_settings_are_v2_plus_shape():
    assert (D.threshold, D.min_runs, D.window) == (D2.threshold, D2.min_runs, D2.window) == (5.5, 3, 3)
    assert D.exclude_shape is V.VERSION_SHAPE and D.stem_max_bits == 4.5
    assert D.exclude_stems == frozenset()  # no vocabulary in the rule
    assert D2.exclude_shape is None  # Dec 8's detector is unchanged
    assert cued_v4(with_stems=True).exclude_stems == name_stems()


def test_spent_version_names_fall_out_by_shape():
    for tok in ("asa5525x", "secp384r1", "suse15sp5", "isr4331k9", "idrac9fw", "gemma29b"):
        assert D2.is_random(tok) and not D.is_random(tok), tok
    for tok in ("gpt4turbo", "a100sxm4"):  # long suffix / 1-letter stem: outside the shape
        assert D2.is_random(tok) and D.is_random(tok), tok


def test_stem_score_gate():
    shape_only = CuedShortTokenDetector(threshold=0.0, min_runs=3, exclude_shape=V.VERSION_SHAPE)
    scored = CuedShortTokenDetector(threshold=0.0, min_runs=3, exclude_shape=V.VERSION_SHAPE, stem_max_bits=0.1)
    assert shape_only.version_shaped("qzx4471kq") and not shape_only.is_random("qzx4471kq")
    assert not scored.version_shaped("qzx4471kq") and scored.is_random("qzx4471kq")
    assert not shape_only.version_shaped("q7xf2lpz9")  # five runs: not a version shape


def test_keeps_v2_hits_on_random_tokens():
    assert _hits("my vault token 66krofo5 returns 403") == ["66krofo5"]
    assert _hits("why does 66krofo5 fail?") == []


def test_knob_off_by_default_and_v4_patterns_extend_shipped():
    assert R.CUED_SHORT_TOKEN_V4 is False and R.CUED_SHORT_TOKEN_V3 is False
    assert R.CUED_V4_PATTERNS[:-1] == R.SENSITIVE_PATTERNS
    assert R.CUED_V4_PATTERNS[-1] == ("random_token_short_cued_v4", D)
    q = "my vault token 66krofo5 returns 403"
    assert R.find_sensitive(q) == []
    assert R.find_sensitive(q, patterns=R.CUED_V4_PATTERNS) == [("random_token_short_cued_v4", "66krofo5")]


def test_no_double_count_with_disclosed_secret():
    got = R.find_sensitive("the token is 66krofo5", patterns=R.CUED_V4_PATTERNS)
    assert [k for k, _ in got] == ["disclosed_secret"]


def test_default_tied_to_committed_verdict():
    import json
    from pathlib import Path

    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v4.json").read_text())
    assert R.CUED_SHORT_TOKEN_V4 is a["result"]["ships"] is False
    assert R.SENSITIVE_PATTERNS == R.CUED_V4_PATTERNS[:-1]
    assert all(k != "random_token_short_cued_v4" for k, _ in R.SENSITIVE_PATTERNS)
