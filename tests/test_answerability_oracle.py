"""Unit tests for the Dec 20 answerability oracle (string handling only)."""

from __future__ import annotations

import pytest

from ops_copilot import answerability_oracle as O
from ops_copilot.answerability_oracle_protocol import ORACLE_SUBSTITUTIONS

QUERIES = {
    "g00-synonym": "What is the present checkout p99 lag?",
    "g01-synonym": "Is the checkout_retry feature switch turned on?",
    "g04-synonym": "What is the left error allowance for checkout?",
    "g05-synonym": "What remediation does the checkout lag runbook recommend?",
    "g07-synonym": "What is the health of the payments-api?",
    "g25-synonym": "When does the prod freeze kick off?",
    "g40-synonym": "What is the Vault AppRole cycling timetable?",
    "g47-synonym": "What is the vault-transit credential cycling contact email?",
    "g50-synonym": "What is the vault-transit key rotation timetable timeframe?",
}
ORACLE = {
    "g00-synonym": "What is the current checkout p99 latency?",
    "g01-synonym": "Is the checkout_retry feature flag enabled?",
    "g04-synonym": "What is the remaining error budget for checkout?",
    "g05-synonym": "What mitigation does the checkout latency runbook recommend?",
    "g07-synonym": "What is the status of the payments-api?",
    "g25-synonym": "When does the production freeze start?",
    "g40-synonym": "What is the Vault AppRole rotation schedule?",
    "g47-synonym": "What is the vault-transit key rotation contact email?",
    "g50-synonym": "What is the vault-transit key rotation schedule window?",
}


@pytest.mark.parametrize("rid", sorted(ORACLE_SUBSTITUTIONS))
def test_oracle_query_restores_source_wording(rid):
    assert O.oracle_query(rid, QUERIES[rid]) == ORACLE[rid]


def test_single_queries_change_one_span_each():
    singles = O.single_queries("g00-synonym", QUERIES["g00-synonym"])
    assert singles == [
        ("present -> current", "What is the current checkout p99 lag?"),
        ("lag -> latency", "What is the present checkout p99 latency?"),
    ]


def test_span_match_is_whole_token_and_unique():
    with pytest.raises(ValueError):
        O.find_span("the lagging lag", "laggingly")
    with pytest.raises(ValueError):
        O.find_span("lag and lag", "lag")
    # 'lag' inside 'lagging' is not a whole-token match
    assert O.find_span("lagging then lag", "lag") == (13, 16)


def test_identifiers_are_not_split():
    # a span may not match inside a hyphenated or underscored identifier
    with pytest.raises(ValueError):
        O.find_span("vault-transit key", "vault")
