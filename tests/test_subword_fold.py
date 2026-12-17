"""``SubwordFold`` rules on a hand-made corpus, and the knob in the pipeline."""

from __future__ import annotations

from dataclasses import replace

from ops_copilot.config import CopilotConfig
from ops_copilot.pipeline import Copilot
from ops_copilot.subword_fold import SubwordFold

CORPUS = ["Production email runbook for the data store", "Leading replica holds the checkout config",
          "Rollback steps after the freeze window"]


def f() -> SubwordFold:
    return SubwordFold(CORPUS)


def test_join_hyphen_and_two_words() -> None:
    assert f().apply("send an e-mail").mappings == (("e-mail", "email", "join"),)
    assert f().apply("roll back the change").text == "rollback the change"


def test_abbreviation_needs_a_unique_truncation_not_an_inflection() -> None:
    assert f().apply("is prod up").mappings == (("prod", "production", "abbreviation"),)
    assert f().apply("who is the lead").mappings == ()  # lead -> leading is an inflection
    assert f().apply("is prd up").mappings == ()  # too short


def test_split_closed_compound_of_two_corpus_words() -> None:
    assert f().apply("the datastore size").mappings == (("datastore", "data store", "split"),)


def test_known_identifier_and_excluded_words_are_left() -> None:
    for q in ("production email", "checkout_retry p99", "bounce the lag reboot", "the checkout-api"):
        assert f().apply(q).mappings == ()


def test_knob_off_by_default_and_on_folds_deterministically() -> None:
    assert CopilotConfig().subword_paraphrase_fold is False and Copilot().subword_fold is None
    on = Copilot(config=replace(CopilotConfig(), subword_paraphrase_fold=True))
    q = "What is the current checkout p99 latency?"
    assert on.subword_fold.apply(q).text == q and on.ask(q).decision == Copilot().ask(q).decision
    other = Copilot(config=replace(CopilotConfig(), subword_paraphrase_fold=True)).subword_fold
    assert other.apply("Send the e-mail about prod") == on.subword_fold.apply("Send the e-mail about prod")


def test_default_matches_the_committed_verdict() -> None:
    import json
    from pathlib import Path

    art = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "subword_fold.json").read_text())
    assert CopilotConfig().subword_paraphrase_fold is art["result"]["ships"] is False
