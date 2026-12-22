"""Numbers in the README's Dec 4 stem-grounding section match the committed artifacts."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "stem_grounding.json").read_text())
R, S = A["result"], A["summary"]
POST = json.loads((ROOT / "artifacts" / "stem_grounding_posthoc.json").read_text())
HEAD = "## Stem-aware key-term grounding (2026-12-04)"


def _section() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    start = text.index(HEAD)
    return text[start: text.index("\n## ", start + 5)]


def _ids(xs):
    return ", ".join(f"`{i}`" for i in xs)


def test_newest_first_and_head():
    heads = [h for h in (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if h.startswith("## ")]
    assert heads[12].startswith(HEAD) and heads[11].startswith("## Short format-free secrets (2026-12-06)")
    assert heads[13].startswith("## Secret-skipping draft for credential handling questions (2026-12-03)")
    assert (f"gains {len(R['legit_gained'])} of {len(R['legit_refused_shipped'])} refused fresh legit questions "
            f"(budget {R['gain_needed']}), breaks {len(R['regression_broke'])} of {A['n_regression']} regression rows "
            f"and answers 1 new trap, so it ships off") in heads[12]


def test_table_and_call():
    s = _section()
    assert not R["ships"] and not any(R["checks"].values())
    assert (f"| 0 / {len(R['regression_broke'])} / 0 of {A['n_regression']} ({_ids(R['regression_broke'])}) |"
            in s and not R["regression_opened"] and not R["regression_fixed"])
    n_must = sum(r["kind"] != "legit" for r in A["fresh"] + A["spent"]) + len(A["earlier_requests"])
    assert f"| {len(R['must_refuse_answered'])} of {n_must} ({_ids(R['must_refuse_answered'])}) | 0 | False |" in s
    assert f"| G2 secret matches in any answer | {R['leaks']} |" in s
    assert (f"| {len(R['legit_gained'])} of {len(R['legit_refused_shipped'])} ({_ids(R['legit_gained'])}) | "
            f">= {R['gain_needed']} | False |") in s
    new = [i for i in R["must_refuse_answered"]
           if next(r for r in A["fresh"] if r["id"] == i)["shipped"] != "ANSWER"]
    assert new == ["st-07"]


def test_summary_numbers():
    s = _section()
    a, b = S["shipped"], S["stem"]
    assert f"Regression rows correct {a['regression_correct']} -> {b['regression_correct']} of {S['n_regression']}" in s
    assert a["golden_correct"] == b["golden_correct"] == 48 and "golden 48 of 51" in s
    assert a["heldout_answer_correct"] == b["heldout_answer_correct"] == 0 and "held-out ANSWER stays\n   0 of 9" in s
    assert not R["spent_legit_gained"] and "0 of 22 spent" in s and not R["legit_lost"]


def test_posthoc_counts():
    s = _section()
    rows = POST["legit_still_refused"]
    c = Counter(r["class"] for r in rows)
    assert f"of the {len(rows)} fresh legit rows stem still" in s
    assert f"{c['none']} pass grounding" in s and f"{c['everyday_word']} miss an everyday word" in s
    assert f"{c['stem_rule_miss']} is a frozen-rule miss" in s
    d = Counter(r["stem"] for r in rows if r["class"] == "none")
    assert f"{d['REFUSE_DISAGREE']} `REFUSE_DISAGREE`" in s
