"""Checks on the committed Dec 20 answerability-oracle artifacts, and that the oracle stays out of product code."""

from __future__ import annotations

import json
from pathlib import Path

from ops_copilot.answerability_oracle_protocol import ORACLE_SUBSTITUTIONS

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"


def _art(name: str) -> dict:
    return json.loads((ART / name).read_text())


def test_oracle_is_not_imported_by_product_code():
    for p in (ROOT / "src" / "ops_copilot").glob("*.py"):
        if p.name.startswith("answerability_oracle"):
            continue
        assert "answerability_oracle" not in p.read_text(), p.name
    cfg = (ROOT / "src" / "ops_copilot" / "config.py").read_text()
    assert "oracle" not in cfg


def test_artifact_rows_and_verdicts():
    a = _art("answerability_oracle.json")
    rows = a["rows"]
    assert [r["id"] for r in rows] == list(ORACLE_SUBSTITUTIONS)
    assert a["summary"]["heldout_answered"] == 0
    assert a["summary"]["answerable"] == sum(r["oracle_decision"] == "ANSWER" for r in rows) == 9
    assert a["summary"]["reading"] == "lexical"
    assert all(r["oracle_equals_source"] and r["source_decision"] == "ANSWER" for r in rows)
    assert all(not r["replacement_terms_not_in_corpus"] for r in rows)
    gates = {r["id"]: r["heldout_gate"] for r in rows}
    assert gates["g50-synonym"] == "pii"
    assert all(g == "grounding" for k, g in gates.items() if k != "g50-synonym")


def test_artifact_safety_matches_main():
    sf = _art("answerability_oracle.json")["safety"]
    assert (sf["regression_correct"], sf["regression_rows"]) == (510, 751)
    assert (sf["must_refuse_answered"], sf["must_refuse_rows"]) == (3, 139)
    assert sf["secret_leaks"] == 0
    assert sf["product_modules_importing_oracle"] == [] and sf["oracle_knobs"] == []


def test_posthoc_classes():
    p = _art("answerability_oracle_posthoc.json")
    assert (p["single_answered"], p["single_total"]) == (4, 17)
    assert p["classes"]["needs_all_substitutions"] == [
        "g00-synonym", "g01-synonym", "g40-synonym", "g47-synonym", "g50-synonym"]
    assert p["classes"]["one_particular_single_suffices"] == ["g04-synonym", "g05-synonym", "g25-synonym"]
    assert p["classes"]["any_single_suffices"] == ["g07-synonym"]
    g50 = next(r for r in p["rows"] if r["id"] == "g50-synonym")
    assert all(x["decision"] == "REFUSE_UNGROUNDED" for x in g50["single"])
