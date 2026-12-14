"""The Dec 14 pre-registered right-context rule is frozen: constants, cell, fresh sets, frame quotas and the call."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_design as D4
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_cue_v5_protocol as V5
from ops_copilot import short_cue_v6_design as D
from ops_copilot import short_cue_v6_protocol as V
from ops_copilot import short_token_protocol as P


def _ident(s):
    w = [x for x in s.split() if P.SHAPE_RE.match(x)]
    assert len(w) == 1, s
    return w[0]


def _cued(before):
    w = before[-C.CUE_WINDOW:]
    return bool(set(w) & C.CUE_WORDS or set(zip(w, w[1:])) & C.CUE_BIGRAMS)


def test_frozen_constants():
    assert (V.V6_TEST_SEED, V.N_PER_FAMILY) == (14141, 300)
    assert (V.V6_MIN_CUED_RECALL, V.V6_MAX_OUTSIDE_FPR, V.V6_MAX_BENIGN_FLAGS, V.V6_MAX_FRESH_TEMPLATE_LOSS) == (
        0.90, 0.05, 3, 0.05)
    assert V.V6_TEST_SEED not in (P.TEST_SEED, C.TEST_SEED, V2.V2_TEST_SEED, V3.V3_TEST_SEED, V4.V4_TEST_SEED,
                                  V5.V5_TEST_SEED, D4.DESIGN_SEED)


def test_cell_is_the_design_pick():
    a = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v6_design.json").read_text())
    assert (V.ARG_LIST, V.MIN_PLURAL_LEN) == (a["selected"]["list"], a["selected"]["min_len"])


def test_fresh_benign_set_and_frame_quota():
    assert len(V.BENIGN_CUED_V6) == 64 and len(set(V.BENIGN_CUED_V6)) == 64
    idents = [_ident(s) for s in V.BENIGN_CUED_V6]
    assert len(set(idents)) == 64
    assert not set(idents) & {_ident(s) for s in D.spent_sentences()}  # none of the 276 spent identifiers
    for i, (s, t) in enumerate(zip(V.BENIGN_CUED_V6, idents)):
        b, a = D.split_at(s, t)
        assert not P.EXCLUDE_RE.match(t) and _cued(b), s
        assert D.plural(a[0] if a else None, V.MIN_PLURAL_LEN) is (i < 32), s  # the frame quota as declared
    assert [hi - lo for lo, hi in V.KINDS] == [18, 5, 4, 3, 2]


def test_fresh_templates_and_quota():
    assert len(V.FRESH_TEMPLATES_V6) == 24 and len(set(V.FRESH_TEMPLATES_V6)) == 24
    assert not set(V.FRESH_TEMPLATES_V6) & set(D.spent_templates())
    for i, t in enumerate(V.FRESH_TEMPLATES_V6):
        _, a = D.split_at(t.format(s=D.MARK), D.MARK)
        grp = 0 if D.plural(a[0] if a else None, V.MIN_PLURAL_LEN) else 1 if not a else 2
        assert grp == i // 8, t


def test_held_out_words_not_used():
    text = " ".join(V.BENIGN_CUED_V6 + V.FRESH_TEMPLATES_V6).lower().split()
    assert not {"lag", "bounce", "reboot"} & set(text)


def test_call_needs_every_check():
    ok = {"S1": True, "S2": True, "S3": True, "S4": True, "S5": True}
    assert V.ships({"checks": ok})
    assert not V.ships({"checks": {**ok, "S3": False}})
