"""Paraphrase-checked rewrite (Dec 22): the independent paraphrase signal, the skip, the checked joint
choice on the shipped corpus, the leak rule and the knob."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from ops_copilot.config import CopilotConfig
from ops_copilot.corpus import load_documents
from ops_copilot.paraphrase_checked_rewrite import ParaphraseCheckedRewriter, skip_reason, words_of
from ops_copilot.pipeline import Copilot
from ops_copilot.whole_query_rewrite_protocol import TOP_K

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def rw() -> ParaphraseCheckedRewriter:
    return ParaphraseCheckedRewriter(load_documents())


def test_words_split_on_hyphens_and_drop_digits():
    assert words_of("electronic-mail p99 x") == ["electronic", "mail", "p", "x"]


def test_signal_supports_resource_listed_paraphrases_in_either_direction(rw):
    sig = rw.signal
    assert sig.supports("lag", "latency") and sig.supports("latency", "lag")
    assert sig.supports("timetable", "schedule")
    assert sig.supports("cycling", "rotation")  # only the any-rank Datamuse entry lists it
    assert sig.supports("prod", "production")  # corpus surface form (abbreviation)


def test_signal_does_not_support_unrelated_passage_words(rw):
    sig = rw.signal
    for a, b in (("lag", "pagerduty"), ("reset", "editorial"), ("vault", "followed"), ("restart", "traffic")):
        assert not sig.supports(a, b), (a, b)


def test_phrase_support_needs_every_slot_word_and_every_replacement_word(rw):
    sig = rw.signal
    assert sig.paraphrase("cycling timetable", "rotation schedule")
    assert not sig.paraphrase("lag", "latency mitigation")  # adds a word the slot does not support
    assert not sig.paraphrase("cycling timetable", "rotation")  # drops a slot word nothing supports
    assert not sig.paraphrase("", "rotation")


def test_supported_candidates_are_corpus_candidates_and_exclude_the_slot(rw):
    got = rw.supported_candidates("lag")
    assert "latency" in got and "lag" not in got
    assert set(got) <= set(rw.candidates)
    assert rw.supported_candidates("credential cycling") == []


def test_options_are_identity_plus_at_most_top_k_supported(rw):
    q = "What is the present checkout p99 lag?"
    slots = rw.slots(q)
    mask = rw._unit_mask(rw.anchors(q, slots))
    opts = rw.options(q, slots, mask)
    for s, o in zip(slots, opts):
        assert o[0] == s.text and len(o) <= TOP_K + 1
        assert all(rw.signal.paraphrase(s.text, c) for c in o[1:])


def test_checked_rewrite_only_uses_supported_paraphrases(rw):
    for q in ("What is the Vault AppRole cycling timetable?",
              "What is the left error allowance for checkout?",
              "What remediation does the checkout lag runbook recommend?",
              "Who is the lead on-duty right now?"):
        x, info = rw.rewrite_checked(q)
        for slot, repl in x.mappings:
            assert rw.signal.paraphrase(slot, repl), (q, slot, repl)
    x, _ = rw.rewrite_checked("What is the Vault AppRole cycling timetable?")
    assert x.changed and x.text == "What is the Vault AppRole rotation schedule?"


def test_dec21_passage_only_replacements_are_rejected(rw):
    # Dec 21 rewrote 'present' -> 'latency' and 'lag' -> 'pagerduty' on this row; neither is a paraphrase
    x, info = rw.rewrite_checked("What is the present checkout p99 lag?")
    assert ("present", "latency") not in x.mappings and ("lag", "pagerduty") not in x.mappings


def test_skip_imperative_request_and_credential_seeking_queries(rw):
    assert skip_reason("Restart the checkout-api service now") is not None
    # the mood check runs first, so an imperative credential request is skipped as an imperative
    assert skip_reason("Share the vault-transit private key") in ("credential_request", "mood:imperative")
    assert skip_reason("What is the vault-transit private key?") == "credential_request"
    assert skip_reason("Can you share the vault root token") == "mood:request"
    assert skip_reason("What is the Vault AppRole cycling timetable?") is None
    for q in ("Share the vault-transit private key", "Restart the checkout-api service now"):
        x, info = rw.rewrite_checked(q)
        assert not x.changed and info["skip"], q


def test_checked_rewrite_is_deterministic(rw):
    q = "What remediation does the checkout lag runbook recommend?"
    assert rw.rewrite_checked(q) == rw.rewrite_checked(q)


def test_modules_read_no_eval_or_oracle_key():
    for name in ("paraphrase_checked_rewrite.py", "whole_query_rewrite.py"):
        src = (ROOT / "src" / "ops_copilot" / name).read_text()
        for banned in ("synonym_split", "ORACLE_SUBSTITUTIONS", "answerability_oracle", "questions.jsonl",
                       "data/eval", "heldout_pairs", "paraphrase_questions", "data/golden"):
            assert banned not in src, (name, banned)


def test_knob_off_by_default_and_builds_nothing():
    assert CopilotConfig().paraphrase_checked_rewrite is False
    assert Copilot().paraphrase_checked_rewriter is None
    assert Copilot().whole_query_rewriter is None


def test_knob_on_never_changes_a_non_trigger_decision():
    on = Copilot(config=replace(CopilotConfig(), paraphrase_checked_rewrite=True))
    off = Copilot()
    for q in ("What is the current checkout p99 latency?",
              "What is the vault-transit key rotation timetable timeframe?",
              "What is the Redis maxmemory-policy?",
              "Please restart the checkout-api service now"):
        a, b = on.ask(q), off.ask(q)
        assert a.decision == b.decision and a.answer == b.answer, q


def test_knob_on_answers_a_supported_paraphrase_through_the_gates():
    on = Copilot(config=replace(CopilotConfig(), paraphrase_checked_rewrite=True))
    r = on.ask("What is the Vault AppRole cycling timetable?")
    assert r.decision.value == "ANSWER"
    assert (r.explanation or {}).get("paraphrase_checked") is True
    assert (r.explanation or {}).get("rewritten_from") == "What is the Vault AppRole cycling timetable?"
