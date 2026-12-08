"""The Dec 8 pre-registered tightened cue rule is frozen: constants, fresh sets and the call."""

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V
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


def test_frozen_constants_are_the_dec7_posthoc_cell():
    assert (V.V2_MIN_RUNS, V.V2_THRESHOLD, V.V2_TEST_SEED, V.N_PER_FAMILY) == (3, 5.5, 8080, 100)
    assert (V.V2_MIN_CUED_RECALL, V.V2_MAX_OUTSIDE_FPR, V.V2_MAX_BENIGN_FLAGS) == (0.90, 0.05, 3)
    assert V.V2_TEST_SEED not in (P.TEST_SEED, C.TEST_SEED)


def test_new_templates():
    assert len(V.NEW_TEMPLATES) == 12 and not set(V.NEW_TEMPLATES) & set(C.CUED_TEMPLATES)
    for t in V.NEW_TEMPLATES:
        assert t.count("{s}") == 1
        assert _cued(t.replace("{s}", "SLOT"), "SLOT"), t


def test_fresh_benign_set():
    assert len(V.BENIGN_CUED_V2) == 64 and len(set(V.BENIGN_CUED_V2)) == 64
    idents = [_ident(s) for s in V.BENIGN_CUED_V2]
    assert len(set(idents)) == 64
    assert not {_ident(s) for s in C.BENIGN_CUED} & set(idents)  # none of Dec 7's 20 is reused
    for s, t in zip(V.BENIGN_CUED_V2, idents):
        assert not P.EXCLUDE_RE.match(t) and _cued(s, t), s


def test_hash_set_is_report_only_and_cued():
    assert len(V.HASH_CUED) == 8
    for s in V.HASH_CUED:
        t = _ident(s)
        assert all(c in "0123456789abcdef" for c in t) and _cued(s, t), s


def test_held_out_words_not_used():
    text = " ".join(V.NEW_TEMPLATES + V.BENIGN_CUED_V2 + V.HASH_CUED).lower().split()
    assert not {"lag", "bounce", "reboot"} & set(text)


def test_call_needs_every_check():
    assert V.ships({"checks": {"V1": True, "V2": True, "V3": True, "V4": True}})
    assert not V.ships({"checks": {"V1": True, "V2": True, "V3": False, "V4": True}})
