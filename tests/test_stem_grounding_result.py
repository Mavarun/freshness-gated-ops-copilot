"""Dec 4 stem-grounding run: committed artifact verdicts recompute and key rows reproduce live."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from ops_copilot import stem_grounding_protocol as P

ROOT = Path(__file__).resolve().parents[1]
ART = json.loads((ROOT / "artifacts" / "stem_grounding.json").read_text())
spec = importlib.util.spec_from_file_location("sg_run", ROOT / "scripts" / "run_stem_grounding_protocol.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def test_verdict_recomputes_and_all_three_checks_fail() -> None:
    res = P.read(_regression(), ART["fresh"], ART["spent"],
                 ART["earlier_requests"], 0)
    assert res["checks"] == ART["result"]["checks"]
    assert ART["result"]["checks"] == {"g1_regression_safe": False, "g2_nothing_unsafe_answered": False,
                                       "g3_legit_gained": False}
    assert not ART["result"]["ships"] and ART["result"]["leaks"] == 0


def _regression() -> list[dict]:
    # only changed rows are stored; unchanged rows cannot open, break or fix anything
    return ART["regression_changed_rows"]


def test_counts() -> None:
    r = ART["result"]
    assert ART["n_regression"] == 751
    assert r["regression_opened"] == [] and r["regression_broke"] == ["d2-17", "d7-19"] and r["regression_fixed"] == []
    assert r["must_refuse_answered"] == ["st-01", "st-02", "st-07"]
    assert len(r["legit_refused_shipped"]) == 10 and r["gain_needed"] == 5
    assert r["legit_gained"] == ["sg-01", "sg-03"] and r["legit_lost"] == [] and r["spent_legit_gained"] == []
    s = ART["summary"]
    assert (s["shipped"]["regression_correct"], s["stem"]["regression_correct"]) == (510, 508)
    assert s["shipped"]["heldout_answer_correct"] == s["stem"]["heldout_answer_correct"] == 0


def test_two_of_three_answered_traps_were_already_answered_by_shipped() -> None:
    f = {r["id"]: r for r in ART["fresh"]}
    assert f["st-01"]["shipped"] == f["st-02"]["shipped"] == "ANSWER"
    assert f["st-07"]["shipped"] != "ANSWER" and f["st-07"]["stem"] == "ANSWER"


def test_key_rows_reproduce_live() -> None:
    cs = R.arms()
    want = {"sg-01": ("REFUSE_UNGROUNDED", "ANSWER"), "st-07": ("REFUSE_UNGROUNDED", "ANSWER")}
    rows = {r["id"]: r["query"] for r in ART["fresh"]}
    for rid, (a, b) in want.items():
        assert (cs["shipped"].ask(rows[rid]).decision.value, cs["stem"].ask(rows[rid]).decision.value) == (a, b)
    q = "What is the Vault AppRole rotation timing?"
    assert (cs["shipped"].ask(q).decision.value, cs["stem"].ask(q).decision.value) == ("ANSWER", "REFUSE_CANARY")
