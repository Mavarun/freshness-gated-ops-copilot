"""The Dec 13 context design reading reads spent data only and its committed artifact reproduces."""

import json
from pathlib import Path

from ops_copilot import short_cue_v5_design as D

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v5_design.json").read_text())


def test_spent_sets_only():
    assert len(D.spent_sentences()) == 212  # Dec 7 20 + Dec 8 64 + Dec 9 64 + Dec 10 64, all spent
    assert len(D.spent_templates()) == 24


def test_assignment_words_never_listed():
    assert not (D.PREP_CORE | D.PREP_WIDE) & D.NEVER
    assert D.PREP_CORE < D.PREP_WIDE


def test_prep_object():
    assert D.prep_object(["recovery", "on"], D.PREP_CORE, 1)
    assert not D.prep_object(["my", "password"], D.PREP_CORE, 2)
    assert not D.prep_object(["reset", "to"], D.PREP_WIDE, 1)  # to is never a context word
    assert D.prep_object(["for", "ci"], D.PREP_CORE, 2) and not D.prep_object(["for", "ci"], D.PREP_CORE, 1)
    assert not D.prep_object(["for", "password"], D.PREP_CORE, 2)  # cue word sits next to the token


def test_words_before_uses_detector_tokenisation():
    assert D.words_before("the token for ci, ab12cd34ef, expired", "ab12cd34ef") == ["the", "token", "for", "ci"]


def test_artifact_reproduces():
    got = D.run()
    got["se_train"] = A["se_train"]  # report only, needs the raw pages
    assert json.loads(json.dumps(got)) == A


def test_selected_cell():
    s = A["selected"]
    assert (s["list"], s["reach"], s["flags_removed"], s["templates_hurt"]) == ("core", 1, 35, 0)
    assert A["n_spent_flags"] == 36 and A["left_after_selected"] == ["idrac9fw"]
    assert A["se_train"]["n_cued"] == 10 and A["se_train"]["n_cued_after_prep"] == 1
