"""The Dec 9 pre-registered name-stem rule is frozen: constants, stem recipe, fresh set and the call."""

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V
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
    assert (V.STEM_MIN_LEN, V.V3_TEST_SEED, V.N_PER_FAMILY) == (3, 9090, 100)
    assert (V.V3_MIN_CUED_RECALL, V.V3_MAX_OUTSIDE_FPR, V.V3_MAX_BENIGN_FLAGS) == (0.90, 0.05, 3)
    assert V.V3_TEST_SEED not in (P.TEST_SEED, C.TEST_SEED, V2.V2_TEST_SEED)


def test_leading_stem():
    assert V.leading_stem("secp384r1") == "secp"
    assert V.leading_stem("gpt4turbo") == "gpt"
    assert V.leading_stem("kb5031354") is None  # 2 letters
    assert V.leading_stem("9e4c7a1b") is None
    assert V.leading_stem("abcdefgh") == "abcdefgh"


def test_fresh_benign_set():
    assert len(V.BENIGN_CUED_V3) == 64 and len(set(V.BENIGN_CUED_V3)) == 64
    idents = [_ident(s) for s in V.BENIGN_CUED_V3]
    assert len(set(idents)) == 64
    spent = {_ident(s) for s in C.BENIGN_CUED + V2.BENIGN_CUED_V2}
    assert not spent & set(idents)  # none of Dec 7's 20 or Dec 8's 64 is reused
    for s, t in zip(V.BENIGN_CUED_V3, idents):
        assert not P.EXCLUDE_RE.match(t) and _cued(s, t), s
    assert [hi - lo for lo, hi, _ in V.KINDS] == [36, 10, 8, 5, 5] and V.KINDS[-1][1] == 64


def test_held_out_words_not_used():
    assert not {"lag", "bounce", "reboot"} & set(" ".join(V.BENIGN_CUED_V3).lower().split())


def test_call_needs_every_check():
    assert V.ships({"checks": {"S1": True, "S2": True, "S3": True, "S4": True}})
    assert not V.ships({"checks": {"S1": True, "S2": True, "S3": False, "S4": True}})
