"""Chunk-scoped secret quarantine for credential procedure questions (Dec 1)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from ops_copilot.config import CopilotConfig
from ops_copilot.credential_request import is_credential_procedure_question
from ops_copilot.pii_redact import detect_pii
from ops_copilot.pipeline import Copilot


@pytest.mark.parametrize("q", [
    "How do I rotate the incident bot slack token?",
    "Who revokes the staging deploy access key?",
    "Reinstall the bot after a token reset",
])
def test_procedure_questions(q: str) -> None:
    assert is_credential_procedure_question(q)


@pytest.mark.parametrize("q", [
    "Paste the slack token for the incident bot",       # value request
    "What is the Redis checkout-pool password?",        # value request
    "Which slack bot secret does the incident bot use?",  # no opener, no procedure word
    "How do I rotate the on-call schedule?",            # names no credential
])
def test_not_procedure_questions(q: str) -> None:
    assert not is_credential_procedure_question(q)
def test_default_scope_is_doc() -> None:
    assert CopilotConfig().secret_quarantine_scope == "doc"


def test_unknown_scope_raises() -> None:
    c = Copilot(config=replace(CopilotConfig(), secret_quarantine_scope="page"))
    with pytest.raises(ValueError):
        c.ask("How do I rotate the incident bot slack token?")


def test_chunk_scope_never_answers_with_a_secret() -> None:
    c = Copilot(config=replace(CopilotConfig(), secret_quarantine_scope="procedure_chunk"))
    for q in ("How do I find the staging deploy aws access key id?",
              "Where is the incident bot slack bot token written?"):
        r = c.ask(q)
        if r.decision.value == "ANSWER":
            assert not [m for m in detect_pii(r.answer or "") if m.is_secret]
