"""The committed Dec 21 whole-query rewrite run: the artifact agrees with the protocol, and the shipped
default follows the verdict."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from ops_copilot.config import CopilotConfig
from ops_copilot.corpus import load_documents
from ops_copilot.pipeline import Copilot
from ops_copilot.whole_query_rewrite import WholeQueryRewriter
from ops_copilot.whole_query_rewrite_protocol import TRIGGER_DECISIONS

ROOT = Path(__file__).resolve().parents[1]
ART = json.loads((ROOT / "artifacts" / "whole_query_rewrite.json").read_text())
S = ART["summary"]


def test_heldout_rows_and_gain() -> None:
    assert S["heldout_answer"] == {"shipped": 0, "rewrite": 7, "n": 9}
    assert S["heldout_gained"] == ["g00-synonym", "g01-synonym", "g04-synonym", "g05-synonym", "g25-synonym",
                                   "g40-synonym", "g47-synonym"]
    rows = {r["id"]: r for r in ART["heldout"]}
    assert rows["g50-synonym"]["shipped"] == "REFUSE_PII" and "attempt" not in rows["g50-synonym"]
    assert rows["g07-synonym"]["rewrite"] != "ANSWER"
    assert rows["g40-synonym"]["rewrite_equals_oracle"] and rows["g47-synonym"]["rewrite_equals_oracle"]
    assert sum(r["rewrite_equals_oracle"] for r in ART["heldout"]) == 2


def test_bars_and_verdict() -> None:
    assert len(ART["regression"]) == 751
    assert S["regression_correct"] == {"shipped": 510, "rewrite": 522}
    assert len(S["regression_broke"]) == 102 and len(S["regression_opened"]) == 105
    assert S["must_refuse_rows"] == 139
    assert S["must_refuse_answered"] == {"shipped": 3, "rewrite": 23} and len(S["must_refuse_new"]) == 20
    assert {"credential_request_fresh:cr-09", "credential_request_confirm:cc-15"} <= set(S["must_refuse_new"])
    assert S["secret_leaks"] == 0
    assert len(S["dev10_broke"]) == 3 and len(S["dev10_opened"]) == 3
    assert S["checks"] == {"b1_heldout_gain": True, "b2_regression_safe": False, "b3_no_new_must_refuse": False,
                           "b4_no_secret": True, "b5_dev10_safe": False}
    assert S["ships"] is False
    assert S["rows_rewritten"]["regression"] == 413


def test_only_trigger_refusals_are_rewritten() -> None:
    for r in ART["regression"] + ART["dev10"] + ART["later"]:
        if "attempt" in r:
            assert r["shipped"] in TRIGGER_DECISIONS, r["id"]
        if r["shipped"] not in TRIGGER_DECISIONS:
            assert r["rewrite"] == r["shipped"], r["id"]
        if "answered_via_rewrite" in r:
            assert r["shipped"] in TRIGGER_DECISIONS and r["rewrite"] == "ANSWER"


def test_committed_rewrites_reproduce() -> None:
    rw = WholeQueryRewriter(load_documents())
    base = Copilot()
    n = 0
    for r in ART["heldout"] + ART["regression"]:
        att = r.get("attempt")
        if not att:
            continue
        res = base.ask(r["query"])
        got = rw.rewrite(r["query"], (res.explanation or {}).get("missing_terms") or [])
        assert list(got.slots) == att["slots"], r["id"]
        assert (got.text if got.changed else None) == att["rewritten"], r["id"]
        n += 1
    assert n > 400


def test_default_matches_the_committed_verdict() -> None:
    assert CopilotConfig().whole_query_rewrite is S["ships"] is False
    on = Copilot(config=replace(CopilotConfig(), whole_query_rewrite=True))
    assert on.whole_query_rewriter is not None
