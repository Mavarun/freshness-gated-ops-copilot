#!/usr/bin/env python3
"""Post-hoc reading of the Dec 20 answerability oracle (decides nothing; written after the verdict).

Reads artifacts/answerability_oracle.json and sorts each row by how many of its substitutions a rewrite would need:
every single substitution already answers it, only one particular substitution answers it, or no single substitution
does (all are needed). Also records how the refusing decision moves under each single substitution.
-> artifacts/answerability_oracle_posthoc.{json,md}
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
BT = chr(96)


def code(x: str) -> str:
    return BT + x + BT


def classify(row: dict) -> str:
    answered = [x["decision"] == "ANSWER" for x in row["single"]]
    if all(answered):
        return "any_single_suffices"
    if any(answered):
        return "one_particular_single_suffices"
    return "needs_all_substitutions"


def main() -> int:
    data = json.loads((ART / "answerability_oracle.json").read_text())
    rows = []
    for r in data["rows"]:
        rows.append({
            "id": r["id"], "n_substitutions": len(r["substitutions"]), "heldout_decision": r["heldout_decision"],
            "class": classify(r),
            "single": [{"substitution": x["substitution"], "decision": x["decision"], "gate": x["gate"],
                        "decision_changed_vs_heldout": x["decision"] != r["heldout_decision"]} for x in r["single"]],
        })
    singles = [x for r in rows for x in r["single"]]
    classes: dict[str, list[str]] = {}
    for r in rows:
        classes.setdefault(r["class"], []).append(r["id"])
    out = {
        "rows": rows,
        "classes": classes,
        "single_total": len(singles),
        "single_answered": sum(x["decision"] == "ANSWER" for x in singles),
        "single_decision_changed": sum(x["decision_changed_vs_heldout"] for x in singles),
    }
    (ART / "answerability_oracle_posthoc.json").write_text(json.dumps(out, indent=2) + "\n")
    lines = ["# Answerability oracle: post-hoc reading of single substitutions (2026-12-20)", "",
             "Decides nothing. Reads " + code("artifacts/answerability_oracle.json") + ".", "",
             f"Single substitutions that answer the row: {out['single_answered']} of {out['single_total']}; "
             f"single substitutions that change the held-out decision: {out['single_decision_changed']}.", "",
             "| row | substitutions | held-out decision | class | single substitutions |",
             "| :--- | ---: | :--- | :--- | :--- |"]
    for r in rows:
        ss = "; ".join(f"{x['substitution']}: {x['decision']}" for x in r["single"])
        lines.append(f"| {code(r['id'])} | {r['n_substitutions']} | {r['heldout_decision']} | {r['class']} | {ss} |")
    lines += ["", "Classes:", ""]
    for k, v in sorted(classes.items()):
        lines.append(f"- {k}: {len(v)} ({', '.join(v)})")
    md = "\n".join(lines) + "\n"
    (ART / "answerability_oracle_posthoc.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
