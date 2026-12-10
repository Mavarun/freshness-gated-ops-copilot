"""The Dec 10 design reading reads spent data only and its committed artifact reproduces."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_token_protocol as P
from ops_copilot import short_cue_v4_design as D

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v4_design.json").read_text())


def test_design_seed_is_not_a_test_seed():
    assert D.DESIGN_SEED not in (P.TEST_SEED, C.TEST_SEED, V2.V2_TEST_SEED, V3.V3_TEST_SEED)
    assert len(D.spent_identifiers()) == 148  # Dec 7 20 + Dec 8 64 + Dec 9 64, all spent


def test_shape():
    rx = D.shape_re(2, 2, 1)
    m = rx.match("isr4331k9")
    assert m and m.groups() == ("isr", "4331", "k")
    assert not rx.match("a100sxm4")  # 1-letter stem, 3-letter suffix
    assert not rx.match("fedora39")  # no suffix
    assert not rx.match("q7xf2lpz9")  # five runs


def test_artifact_reproduces():
    got = D.run()
    assert json.loads(json.dumps(got)) == A


def test_selected_cell():
    s = A["selected"]
    assert (s["stem_min"], s["suffix_max"], s["trail_max"], s["threshold"]) == (2, 2, 1, 4.5)
    assert (s["flags_removed"], s["pos_lost"], s["recall"]) == (10, 13, 0.906)
    assert len(A["spent_v2_flags"]) == 20 and A["v2_recall"] == 0.9103 and A["n_cells"] == 288
    assert A["shape_only_max_removed"]["recall"] < 0.75  # shape alone costs too much recall
