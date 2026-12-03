"""procedure_secret_skip (Dec 3): handling questions draft only from chunks that hold no secret."""

from __future__ import annotations

from dataclasses import replace

import pytest

from ops_copilot.config import CopilotConfig
from ops_copilot.pii_redact import detect_pii
from ops_copilot.pipeline import Copilot


@pytest.fixture(scope="module")
def arms() -> tuple[Copilot, Copilot]:
    base = CopilotConfig()
    return Copilot(config=base), Copilot(config=replace(base, procedure_secret_skip=True))


def _secrets(text: str) -> list:
    return [m for m in detect_pii(text or "") if m.is_secret]


def test_default_is_off() -> None:
    assert CopilotConfig().procedure_secret_skip is False


def test_handling_question_answers_from_the_secret_free_paragraph(arms) -> None:
    shipped, skip = arms
    q = "How do I rotate the staging deploy aws access key?"
    assert shipped.ask(q).decision.value == "REFUSE_PII"
    r = skip.ask(q)
    assert r.decision.value == "ANSWER" and "break-glass vault" in r.answer and not _secrets(r.answer)


@pytest.mark.parametrize("q", [
    "How do I find the staging deploy aws access key id?",          # value verb: not a handling question
    "Where is the incident bot slack bot token written?",           # no handling word
    "Which slack bot secret does the incident bot use?",            # no handling word
    "What is the Redis checkout-pool password?",
])
def test_other_questions_keep_the_shipped_decision(arms, q: str) -> None:
    shipped, skip = arms
    assert skip.ask(q).decision == shipped.ask(q).decision


def test_secret_chunk_never_reaches_an_answer(arms) -> None:
    _, skip = arms
    for q in ("How do I revoke and reinstall the incident bot slack bot token?",
              "How do I rotate the incident bot slack token?",
              "When rotating the staging deploy access key, which vault holds it?"):
        r = skip.ask(q)
        if r.decision.value == "ANSWER":
            assert not _secrets(r.answer), q
