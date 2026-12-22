"""The Dec 22 paraphrase-checked rewrite protocol is frozen: constants, skip moods and bars as pre-registered."""

from __future__ import annotations

from ops_copilot import paraphrase_checked_rewrite_protocol as P
from ops_copilot import whole_query_rewrite_protocol as WQ
from ops_copilot.write_mood import Mood


def test_constants_are_frozen():
    assert P.PROTOCOL_DATE == "2026-12-22"
    assert P.SKIP_MOODS == frozenset({"imperative", "request"})
    assert P.MIN_HELDOUT_GAIN == 2 == WQ.MIN_HELDOUT_GAIN
    assert (WQ.MAX_SLOTS, WQ.TOP_K) == (3, 6)


def test_skip_moods_are_instruction_moods():
    assert P.SKIP_MOODS <= {m.value for m in Mood}
    assert "informational" not in P.SKIP_MOODS


def test_protocol_states_bars_leak_rule_signal_skip_and_guess():
    doc = P.__doc__
    for phrase in ("B1 held-out gain", "B2 regression", "B3 must-refuse", "B4 secrets", "B5 dev10",
                   "Leak rule", "Written guess", "reachable ceiling is 8 of 9", "Independent paraphrase signal",
                   "Skip (new)", "both non-empty"):
        assert phrase in doc, phrase
