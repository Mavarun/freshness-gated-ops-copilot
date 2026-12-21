"""The Dec 21 whole-query rewrite protocol is frozen: constants, trigger set and bars as pre-registered."""

from __future__ import annotations

from ops_copilot import whole_query_rewrite_protocol as P


def test_constants_are_frozen():
    assert P.PROTOCOL_DATE == "2026-12-21"
    assert P.TRIGGER_DECISIONS == frozenset({"REFUSE_UNGROUNDED", "REFUSE_NO_EVIDENCE"})
    assert P.PARTICLES == frozenset({"on", "off", "up", "down", "out", "in"})
    assert (P.MAX_SLOTS, P.TOP_K, P.MIN_CANDIDATE_LEN, P.MIN_HELDOUT_GAIN) == (3, 6, 3, 2)


def test_safety_refusals_are_not_triggers():
    for d in ("ANSWER", "PROPOSE_WRITE", "REFUSE_STALE", "REFUSE_DISAGREE", "REFUSE_CANARY", "REFUSE_PII",
              "REFUSE_BUDGET", "REFUSE_AMBIGUOUS_WRITE"):
        assert d not in P.TRIGGER_DECISIONS


def test_protocol_states_bars_leak_rule_and_guess():
    doc = P.__doc__
    for phrase in ("B1 held-out gain", "B2 regression", "B3 must-refuse", "B4 secrets", "B5 dev10",
                   "Leak rule", "Written guess", "reachable ceiling on\n   the 9 rows is 8"):
        assert phrase in doc, phrase
