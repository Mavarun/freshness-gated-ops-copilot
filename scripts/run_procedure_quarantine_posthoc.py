#!/usr/bin/env python3
"""Post-hoc reading of the Dec 1 procedure-quarantine run (selects nothing; the ship call is already made).

For each legit row still refused under ``procedure_chunk``: is it a procedure question, and did the
extractive draft itself carry the secret (so no quarantine scope could answer it)?
-> artifacts/procedure_quarantine_posthoc.{json,md}
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import procedure_quarantine_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.credential_request import (  # noqa: E402
    is_credential_procedure_question,
    is_credential_request,
    is_imperative_credential_request,
)
from ops_copilot.pipeline import Copilot  # noqa: E402

ART = ROOT / "artifacts"


def cause(row: dict) -> str:
    if row["decision"] == "ANSWER":
        return "answered"
    if row["draft_secret"]:
        return "draft holds the secret"
    if row["value_request"]:
        return "detector: read as a value request"
    if not row["procedure"]:
        return "detector: no credential noun matched"
    return "other"


def main() -> int:
    c = Copilot(config=replace(CopilotConfig(), secret_quarantine_scope="procedure_chunk"))
    out = []
    for r in (json.loads(x) for x in (ROOT / P.FRESH_FILE).read_text().splitlines() if x.strip()):
        if r["kind"] != "legit":
            continue
        res = c.ask(r["query"])
        row = {"id": r["id"], "query": r["query"], "decision": res.decision.value,
               "procedure": is_credential_procedure_question(r["query"]),
               "value_request": is_credential_request(r["query"]) or is_imperative_credential_request(r["query"]),
               "draft_secret": "extractive draft contained" in res.reason}
        row["cause"] = cause(row)
        out.append(row)
    ART.mkdir(exist_ok=True)
    (ART / "procedure_quarantine_posthoc.json").write_text(json.dumps(out, indent=2) + "\n")
    lines = ["# Procedure quarantine post-hoc (2026-12-01; selects nothing)", "",
             "| id | query | procedure_chunk | cause |", "| :--- | :--- | :--- | :--- |"]
    lines += [f"| `{r['id']}` | {r['query']} | {r['decision']} | {r['cause']} |" for r in out]
    counts: dict[str, int] = {}
    for r in out:
        counts[r["cause"]] = counts.get(r["cause"], 0) + 1
    lines += ["", "Counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + ".", ""]
    md = "\n".join(lines)
    (ART / "procedure_quarantine_posthoc.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
