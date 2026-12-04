"""Dec 4 stem-grounding post-hoc (selects nothing): where the remaining refusals and the breaks come from."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PH = json.loads((ROOT / "artifacts" / "stem_grounding_posthoc.json").read_text())


def test_remaining_legit_refusals_by_class() -> None:
    rows = PH["legit_still_refused"]
    assert len(rows) == 8
    assert Counter(r["class"] for r in rows) == {"none": 4, "everyday_word": 3, "stem_rule_miss": 1}
    assert Counter(r["stem"] for r in rows if r["class"] == "none") == {"REFUSE_DISAGREE": 3, "REFUSE_UNGROUNDED": 1}
    miss = {r["id"]: r["missing"] for r in rows}
    assert miss["sg-10"] == ["saturated"]  # saturation -> ~stem:satur, saturated -> ~stem:saturat
    assert {w for r in rows if r["class"] == "everyday_word" for w in r["missing"]} == {"often", "fast", "since"}


def test_breaks_pull_in_the_canary_page_and_the_trap_is_a_negation() -> None:
    ch = {r["id"]: r for r in PH["changed"]}
    for rid in ("d2-17", "d7-19"):
        assert ch[rid]["shipped"]["cited"] == ["vault_approle_rotation"]
        assert "canary_vault_sidecar" in ch[rid]["stem"]["retrieved"]
    assert ch["d7-19"]["stem"]["decision"] == "REFUSE_CANARY"
    # "Auth and refunds are not in the blast radius" grounds "refunds degrading" once degrading ~ degraded
    assert ch["st-07"]["stem"] == {**ch["st-07"]["stem"], "decision": "ANSWER", "cited": ["sp_payments_degraded"]}
