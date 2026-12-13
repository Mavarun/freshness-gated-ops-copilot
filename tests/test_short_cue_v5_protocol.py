"""The Dec 13 pre-registered context rule is frozen: constants, word list, fresh sets, frame quota and the call."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_design as D4
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_cue_v5_design as D
from ops_copilot import short_cue_v5_protocol as V
from ops_copilot import short_token_protocol as P


def _ident(s):
    w = [x for x in s.split() if P.SHAPE_RE.match(x)]
    assert len(w) == 1, s
    return w[0]


def _cued(before):
    w = before[-C.CUE_WINDOW:]
    return bool(set(w) & C.CUE_WORDS or set(zip(w, w[1:])) & C.CUE_BIGRAMS)


def test_frozen_constants():
    assert (V.V5_TEST_SEED, V.N_PER_FAMILY, V.CONTEXT_REACH) == (13131, 300, 1)
    assert (V.V5_MIN_CUED_RECALL, V.V5_MAX_OUTSIDE_FPR, V.V5_MAX_BENIGN_FLAGS, V.V5_MAX_FRESH_TEMPLATE_LOSS) == (
        0.90, 0.05, 3, 0.05)
    assert V.V5_TEST_SEED not in (P.TEST_SEED, C.TEST_SEED, V2.V2_TEST_SEED, V3.V3_TEST_SEED, V4.V4_TEST_SEED,
                                  D4.DESIGN_SEED)


def test_word_list_is_the_design_pick():
    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v5_design.json").read_text())
    assert V.CONTEXT_PREPS == D.LISTS[a["selected"]["list"]] and V.CONTEXT_REACH == a["selected"]["reach"]
    assert not V.CONTEXT_PREPS & D.NEVER


def test_fresh_benign_set_and_frame_quota():
    assert len(V.BENIGN_CUED_V5) == 64 and len(set(V.BENIGN_CUED_V5)) == 64
    idents = [_ident(s) for s in V.BENIGN_CUED_V5]
    assert len(set(idents)) == 64
    assert not set(idents) & {_ident(s) for s in D.spent_sentences()}  # none of the 212 spent identifiers
    for i, (s, t) in enumerate(zip(V.BENIGN_CUED_V5, idents)):
        b = D.words_before(s, t)
        assert not P.EXCLUDE_RE.match(t) and _cued(b), s
        assert D.prep_object(b, V.CONTEXT_PREPS | D.PREP_WIDE, 1) is (i < 32), s  # the frame quota as declared
    assert [hi - lo for lo, hi in V.KINDS] == [18, 5, 4, 3, 2]


def test_fresh_templates():
    assert len(V.FRESH_TEMPLATES_V5) == 24 and not set(V.FRESH_TEMPLATES_V5) & set(D.spent_templates())
    mark = "zq9x7k2m4w"
    prev = [D.words_before(t.format(s=mark).lower(), mark)[-1:] for t in V.FRESH_TEMPLATES_V5 if t != "token={s}"]
    assert sorted(p[0] for p in prev if p and p[0] in V.CONTEXT_PREPS | D.NEVER) == ["from", "to", "to", "with"]


def test_held_out_words_not_used():
    text = " ".join(V.BENIGN_CUED_V5 + V.FRESH_TEMPLATES_V5).lower().split()
    assert not {"lag", "bounce", "reboot"} & set(text)


def test_call_needs_every_check():
    ok = {"S1": True, "S2": True, "S3": True, "S4": True, "S5": True}
    assert V.ships({"checks": ok})
    assert not V.ships({"checks": {**ok, "S5": False}})
