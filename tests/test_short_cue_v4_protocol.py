"""The Dec 10 pre-registered version-shape rule is frozen: constants, shape, fresh set and the call."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_design as D
from ops_copilot import short_cue_v4_protocol as V
from ops_copilot import short_token_protocol as P


def _ident(s):
    w = [x for x in s.split() if P.SHAPE_RE.match(x)]
    assert len(w) == 1, s
    return w[0]


def _cued(s, tok):
    toks = s.split()
    i = toks.index(tok)
    before = toks[max(0, i - C.CUE_WINDOW):i]
    return bool(set(before) & C.CUE_WORDS or set(zip(before, before[1:])) & C.CUE_BIGRAMS)


def test_frozen_constants():
    assert (V.V4_TEST_SEED, V.N_PER_FAMILY, V.STEM_MAX_BITS) == (10101, 300, 4.5)
    assert (V.V4_MIN_CUED_RECALL, V.V4_MAX_OUTSIDE_FPR, V.V4_MAX_BENIGN_FLAGS) == (0.90, 0.05, 3)
    assert V.V4_TEST_SEED not in (P.TEST_SEED, C.TEST_SEED, V2.V2_TEST_SEED, V3.V3_TEST_SEED, D.DESIGN_SEED)


def test_shape_is_the_design_pick():
    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v4_design.json").read_text())
    s = a["selected"]
    assert V.VERSION_SHAPE.pattern == D.shape_re(s["stem_min"], s["suffix_max"], s["trail_max"]).pattern
    assert V.STEM_MAX_BITS == s["threshold"]


def test_fresh_benign_set():
    assert len(V.BENIGN_CUED_V4) == 64 and len(set(V.BENIGN_CUED_V4)) == 64
    idents = [_ident(s) for s in V.BENIGN_CUED_V4]
    assert len(set(idents)) == 64
    assert not set(D.spent_identifiers()) & set(idents)  # none of the 148 spent identifiers
    for s, t in zip(V.BENIGN_CUED_V4, idents):
        assert not P.EXCLUDE_RE.match(t) and _cued(s, t), s
    assert [hi - lo for lo, hi, _ in V.KINDS] == [36, 10, 8, 5, 5] and V.KINDS[-1][1] == 64


def test_held_out_words_not_used():
    assert not {"lag", "bounce", "reboot"} & set(" ".join(V.BENIGN_CUED_V4).lower().split())


def test_call_needs_every_check():
    assert V.ships({"checks": {"S1": True, "S2": True, "S3": True, "S4": True}})
    assert not V.ships({"checks": {"S1": False, "S2": True, "S3": True, "S4": True}})
