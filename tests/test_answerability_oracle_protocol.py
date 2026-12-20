"""Protocol checks for the Dec 20 answerability oracle: the frozen substitutions follow the committed split and
rebuild the frozen oracle queries. These checks read no pipeline decision."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ops_copilot import answerability_oracle_protocol as P

ROOT = Path(__file__).resolve().parents[1]

FROZEN_QUERIES = {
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
FROZEN_ORACLE = {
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


def apply(query: str, subs) -> str:
    for span, term in subs:
        query, n = re.subn(rf"(?<![\w-]){re.escape(span)}(?![\w-])", term, query, flags=re.I)
        assert n == 1, (span, query)
    return query


def test_nine_rows_frozen():
    assert len(P.ORACLE_SUBSTITUTIONS) == 9
    assert set(P.ORACLE_SUBSTITUTIONS) == set(FROZEN_QUERIES)


def test_substitutions_invert_the_applied_pairs():
    split = json.loads((ROOT / "data" / "golden" / "synonym_split.json").read_text())
    for rid, subs in P.ORACLE_SUBSTITUTIONS.items():
        pairs = {tuple(p.split("->")) for p in split["rows"][rid]["pairs"]}
        for span, term in subs:
            assert (term, span) in pairs, (rid, span, term, pairs)
        # every applied pair is undone
        undone = {(term, span) for span, term in subs}
        assert undone == pairs, (rid, undone, pairs)


def test_oracle_queries_match_frozen_text_and_source_question():
    golden = [json.loads(x) for x in (ROOT / "data" / "golden" / "questions.jsonl").read_text().splitlines() if x.strip()]
    for rid, subs in P.ORACLE_SUBSTITUTIONS.items():
        oracle = apply(FROZEN_QUERIES[rid], subs)
        assert oracle == FROZEN_ORACLE[rid]
        idx = int(rid[1:3])
        assert oracle == golden[idx]["query"]
        assert golden[idx]["expect_decision"] == "ANSWER"


def test_reading_rule_constants():
    assert P.NOT_LEXICAL_IF_AT_MOST < P.LEXICAL_IF_AT_LEAST
    assert (P.LEXICAL_IF_AT_LEAST, P.NOT_LEXICAL_IF_AT_MOST) == (7, 3)
