"""The Dec 7 cued short-token protocol is frozen: constants, sets and the call."""

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_token_protocol as P


def test_frozen_constants():
    assert (C.CUE_THRESHOLD, C.CUE_WINDOW, C.TEST_SEED, C.N_PER_FAMILY) == (5.0, 3, 7070, 100)
    assert (C.MIN_CUED_RECALL, C.MAX_OUTSIDE_FPR, C.MAX_BENIGN_FLAGS) == (0.90, 0.05, 1)
    assert "key" not in C.CUE_WORDS and "code" not in C.CUE_WORDS  # dev: "public key of account1"
    assert ("api", "key") in C.CUE_BIGRAMS


def test_sets_shape():
    assert len(C.CUED_TEMPLATES) == 12 and len(set(C.CUED_TEMPLATES)) == 12
    assert all(t.count("{s}") == 1 for t in C.CUED_TEMPLATES)
    assert len(C.BENIGN_CUED) == 20 and len(set(C.BENIGN_CUED)) == 20
    for s in C.BENIGN_CUED:
        # each benign sentence holds exactly one letter+digit 8-11 character identifier
        assert sum(bool(P.SHAPE_RE.match(w)) for w in s.split()) == 1, s


def test_every_template_has_a_cue_before_the_slot():
    for t in C.CUED_TEMPLATES:
        before = [w.strip(",.").lower() for w in t.split("{s}")[0].split()][-C.CUE_WINDOW:]
        pairs = set(zip(before, before[1:]))
        assert set(before) & C.CUE_WORDS or pairs & C.CUE_BIGRAMS, t


def test_held_out_words_not_used():
    text = " ".join(C.CUED_TEMPLATES + C.BENIGN_CUED).lower().split()
    assert not {"lag", "bounce", "reboot"} & set(text)


def test_call_needs_every_check():
    assert C.ships({"checks": {"C1": True, "C2": True, "C3": True, "C4": True}})
    assert not C.ships({"checks": {"C1": True, "C2": True, "C3": False, "C4": True}})
