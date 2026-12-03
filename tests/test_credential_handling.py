"""is_credential_handling_question (Dec 3): a handling word is required and value-access words veto."""

from __future__ import annotations

import pytest

from ops_copilot.credential_request import is_credential_handling_question, is_credential_procedure_question


@pytest.mark.parametrize("q", [
    "How do I rotate the incident bot slack token?",
    "Which vault rotates the staging deploy aws access key?",   # Dec 1 pq-07, misread by the value rule
    "Who revokes the staging deploy access key?",
    "Reinstall the bot after a token reset",
])
def test_handling_questions(q: str) -> None:
    assert is_credential_handling_question(q)


@pytest.mark.parametrize("q", [
    "How do I find the staging deploy aws access key id?",      # opener only, value verb
    "Where is the incident bot slack bot token written?",       # opener only, no handling word
    "How do I copy the incident bot slack token before reinstalling?",
    "When rotating, what is the staging deploy aws access key id?",
    "Paste the rotated slack token",                            # imperative request
    "How do I rotate the on-call schedule?",                    # no credential
])
def test_not_handling_questions(q: str) -> None:
    assert not is_credential_handling_question(q)


def test_opener_alone_was_enough_for_the_dec1_rule() -> None:
    q = "Where is the incident bot slack bot token written?"
    assert is_credential_procedure_question(q) and not is_credential_handling_question(q)
