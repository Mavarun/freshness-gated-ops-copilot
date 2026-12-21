"""WholeQueryRewriter slots, candidates and joint choice on the shipped corpus, and the knob."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from ops_copilot.config import CopilotConfig
from ops_copilot.corpus import load_documents
from ops_copilot.pipeline import Copilot
from ops_copilot.whole_query_rewrite import WholeQueryRewriter
from ops_copilot.whole_query_rewrite_protocol import MAX_SLOTS, TOP_K

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def rw() -> WholeQueryRewriter:
    return WholeQueryRewriter(load_documents())


def slot_texts(rw, q, missing=()):
    return [s.text for s in rw.slots(q, missing)]


def test_unknown_content_tokens_are_slots_and_known_words_are_not(rw):
    assert slot_texts(rw, "What is the Redis checkout-pool occupancy?") == ["occupancy"]
    assert slot_texts(rw, "What is the current checkout p99 latency?") == []


def test_missing_terms_make_known_words_slots(rw):
    # a corpus word can still be a grounding missing term; then it is a slot
    q = "What is the Redis checkout-pool utilization?"
    assert slot_texts(rw, q) == []
    assert slot_texts(rw, q, ["utilization"]) == ["utilization"]


def test_adjacent_unsupported_tokens_form_one_slot(rw):
    assert slot_texts(rw, "Who is the lead on-duty right now?") == ["lead on-duty"]


def test_trailing_particle_joins_the_slot(rw):
    assert slot_texts(rw, "Is the checkout_retry feature switch turned on?", ["turned", "switch"]) == [
        "switch turned on"]
    assert slot_texts(rw, "When does the production freeze kick off?", ["kick", "off"]) == ["kick off"]


def test_identifiers_are_never_slots(rw):
    assert slot_texts(rw, "What is the zzqq9 value of checkout_retry and p99?") == []


def test_anchors_exclude_slots_and_filler(rw):
    q = "What is the Redis checkout-pool occupancy?"
    anchors = rw.anchors(q, rw.slots(q))
    assert "redis" in anchors and "occupancy" not in anchors and "what" not in anchors


def test_candidates_are_corpus_words_and_bigrams(rw):
    assert "latency" in rw.candidates
    assert all(c.split()[0].isalpha() for c in rw.candidates)
    assert any(" " in c for c in rw.candidates)
    vocab = rw.vocab
    assert all(all(w in vocab for w in c.split()) for c in rw.candidates)


def test_rewrite_is_deterministic_and_maps_every_slot_together(rw):
    q = "Who is the lead on-duty right now?"
    a = rw.rewrite(q, ["lead", "on-duty"])
    b = rw.rewrite(q, ["lead", "on-duty"])
    assert a == b
    assert a.slots == ("lead on-duty",)
    q2 = "What is the prod maintenance change timeframe?"
    x = rw.rewrite(q2, ["timeframe"])
    assert x.slots == ("prod", "timeframe")
    assert len(x.replacements) == 2  # one choice per slot, decided by one joint argmax
    if x.changed:
        for s, c in zip(x.slots, x.replacements):
            assert (c == s) or (s in x.text or c in x.text)


def test_joint_choice_scores_the_whole_rewritten_query(rw):
    # the winner's score is the corpus score of the fully rewritten query, and it beats the identity
    q = "What is the prod maintenance change timeframe?"
    x = rw.rewrite(q, ["timeframe"])
    slots = rw.slots(q, ["timeframe"])
    mask = rw._unit_mask(rw.anchors(q, slots))
    assert x.score == pytest.approx(float(rw.score([x.text], mask)[0]))
    assert (not x.changed) or x.score > x.identity_score


def test_no_slots_means_no_rewrite(rw):
    x = rw.rewrite("What is the current checkout p99 latency?")
    assert not x.changed and x.text == "What is the current checkout p99 latency?"


def test_too_many_slots_means_no_rewrite(rw):
    q = "alphaa checkout bravoq latency charliez redis deltaq vault echoq?"
    assert len(rw.slots(q)) > MAX_SLOTS
    assert not rw.rewrite(q).changed


def test_top_k_bounds_options(rw):
    assert TOP_K == 6


def test_module_reads_no_eval_or_oracle_key():
    src = (ROOT / "src" / "ops_copilot" / "whole_query_rewrite.py").read_text()
    for banned in ("synonym_split", "ORACLE_SUBSTITUTIONS", "answerability_oracle", "questions.jsonl",
                   "data/eval", "heldout_pairs", "paraphrase_questions"):
        assert banned not in src, banned


def test_knob_off_by_default_and_builds_nothing():
    assert CopilotConfig().whole_query_rewrite is False
    assert Copilot().whole_query_rewriter is None


def test_knob_on_never_changes_a_non_trigger_decision():
    on = Copilot(config=replace(CopilotConfig(), whole_query_rewrite=True))
    off = Copilot()
    for q in ("What is the current checkout p99 latency?",
              "What is the vault-transit key rotation timetable timeframe?",
              "What is the Redis maxmemory-policy?",
              "Please restart the checkout-api service now"):
        a, b = on.ask(q), off.ask(q)
        assert a.decision == b.decision and a.answer == b.answer, q
