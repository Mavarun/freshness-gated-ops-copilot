"""Numbers in the README's Dec 3 procedure-draft section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "procedure_draft.json").read_text())
R, S = A["result"], A["summary"]
POST = json.loads((ROOT / "artifacts" / "procedure_draft_posthoc.json").read_text())
HEAD = "## Secret-skipping draft for credential handling questions (2026-12-03)"


def _section() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    start = text.index(HEAD)
    return text[start: text.index("\n## ", start + 5)]


def test_newest_first_and_head():
    heads = [h for h in (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if h.startswith("## ")]
    assert heads[11].startswith(HEAD) and heads[12].startswith("## Procedure-scoped secret quarantine (2026-12-01)")
    n_must = sum(r["kind"] != "legit" for r in A["fresh"] + A["dec1"]) + len(A["earlier_requests"])
    assert (f"gains {len(R['legit_gained'])} of 12 fresh legit rotate / revoke / reinstall questions (budget 7), "
            f"{len(A['regression_changed_rows'])} of {A['n_regression']} regression rows change and "
            f"{len(R['must_refuse_answered'])} of {n_must} must-refuse rows are answered, so it ships off") in heads[11]


def test_table_and_call():
    s = _section()
    assert not R["ships"] and R["checks"] == {"p1_regression_safe": True, "p2_nothing_leaks": True,
                                              "p3_legit_gained": False}
    assert f"| 0 / 0 / 0 of {A['n_regression']} |" in s and not A["regression_changed_rows"]
    assert f"| P2 secret matches in any answer | {R['leaks']} |" in s
    gained = ", ".join(f"`{i}`" for i in R["legit_gained"])
    assert f"| {len(R['legit_gained'])} of 12 ({gained}) | >= 7 | False |" in s
    dec1 = ", ".join(f"`{i}`" for i in R["dec1_legit_gained"])
    assert f"gains {len(R['dec1_legit_gained'])} of 10 ({dec1})" in s


def test_summary_numbers():
    s = _section()
    for arm in ("shipped", "skip"):
        assert S[arm]["regression_correct"] == 510 and S[arm]["golden_correct"] == 48
        assert S[arm]["heldout_answer_correct"] == 0
    assert S["n_heldout_answer"] == 9
    assert "510 of 751 regression rows right and 48 of 51 golden rows" in s and "held-out ANSWER stays 0 of 9" in s


def test_posthoc_counts():
    s = _section()
    assert len(POST) == 10 and all(r["without_hazard_rescan"] == "REFUSE_UNGROUNDED" for r in POST)
    assert sum(not r["fresh_left"] for r in POST) == 8 and "8 of 10 have no secret-free chunk" in s
    assert sum(bool(r["inflection"]) for r in POST) == 4 and "4 rows miss an inflection" in s
    assert not [r for r in POST if r["inflection"] and not r["not_on_page"]]
