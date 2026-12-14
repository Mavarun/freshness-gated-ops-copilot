"""The Dec 14 right-context design reading reads spent data only and its committed artifact reproduces."""

import json
from pathlib import Path

from ops_copilot import short_cue_v6_design as D

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v6_design.json").read_text())


def test_spent_sets_only():
    assert len(D.spent_sentences()) == 276  # Dec 7 20 + Dec 8 / 9 / 10 / 13 64 each, all spent
    assert len(D.spent_templates()) == 48  # Dec 7 / 8 24 + Dec 13 fresh 24, all spent


def test_plural_shape():
    assert D.plural("firewalls") and D.plural("keys") and D.plural("pods")
    assert not D.plural("class") and not D.plural("status") and not D.plural("this") and not D.plural("is")
    assert not D.plural("keys", 6) and not D.plural("v2s") and not D.plural(None)


def test_argument_openers():
    assert D.argument("the") and D.argument("403") and not D.argument(None)
    assert not D.argument("locally") and D.argument("locally", D.ARG_SHAPES_WIDE)
    assert not D.argument("tonight", D.ARG_SHAPES_WIDE)


def test_head_noun_veto():
    w = D.ARG_SHAPES_WIDE
    assert D.head_noun_after(["keys"], w)  # end of text after the plural
    assert D.head_noun_after(["hosts", "is"], w)
    assert not D.head_noun_after(["returns", "403"], w)  # verb + argument: a paste
    assert not D.head_noun_after(["works", "locally"], w) and D.head_noun_after(["works", "locally"])
    assert not D.head_noun_after(["routers", "expired"], w)  # known miss: an -ed verb after the head noun
    assert not D.head_noun_after([], w)


def test_split_uses_detector_tokenisation():
    assert D.split_at("the token for ci, ab12cd34ef, expired", "ab12cd34ef") == (
        ["the", "token", "for", "ci"], ["expired"])


def test_artifact_reproduces():
    got = D.run()
    got["se_train"] = A["se_train"]  # report only, needs the raw pages
    assert json.loads(json.dumps(got)) == A


def test_selected_cell():
    s = A["selected"]
    assert (s["list"], s["min_len"], s["flags_removed"], s["templates_hurt"]) == ("wide", 4, 28, 0)
    assert A["n_spent_flags"] == 47 and len(A["left_after_selected"]) == 19
    assert [(r["list"], r["min_len"], r["templates_hurt"]) for r in A["grid"]] == [
        ("core", 4, 3), ("core", 6, 1), ("wide", 4, 0), ("wide", 6, 0)]
    assert A["se_train"]["n_cued"] == 10 and A["se_train"]["n_cued_head_noun"] == 0
