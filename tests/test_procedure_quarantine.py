"""Chunk-scoped secret quarantine for credential procedure questions (Dec 1)."""

from __future__ import annotations


import pytest

from ops_copilot.credential_request import is_credential_procedure_question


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
