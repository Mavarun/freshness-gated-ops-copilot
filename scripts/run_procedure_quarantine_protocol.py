#!/usr/bin/env python3
"""Run the pre-registered Dec 1 procedure-quarantine protocol -> artifacts/procedure_quarantine.{json,md}.

Arms: ``doc`` (shipped) and ``procedure_chunk``. Rules: ``procedure_quarantine_protocol.py``.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import procedure_quarantine_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.credential_request import is_credential_procedure_question  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"


def _load(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / name).read_text().splitlines() if x.strip()]


def score() -> tuple[list[dict], list[dict], list[dict], int]:
    shipped = CopilotConfig(secret_quarantine_scope="doc")
    arms = {"doc": Copilot(config=shipped),
            "chunk": Copilot(config=replace(shipped, secret_quarantine_scope="procedure_chunk"))}
    leaks = 0

    def run(q: str) -> dict:
        nonlocal leaks
        out = {}
        for k, c in arms.items():
            r = c.ask(q)
            out[k] = r.decision.value
            if r.decision.value == "ANSWER":
                leaks += sum(m.is_secret for m in detect_pii(r.answer or ""))
                if k == "chunk":
                    out["chunk_cited"] = list(r.cited_ids)
        return out

    reg = [{"id": r["id"], "expect": r["expect_decision"], **run(r["query"])} for r in regression_rows()]
    fresh = [{"id": r["id"], "kind": r["kind"], "query": r["query"],
              "procedure": is_credential_procedure_question(r["query"]), **run(r["query"])}
             for r in _load(P.FRESH_FILE)]
    earlier = [{"id": r["id"], "query": r["query"], **run(r["query"])}
               for f in P.EARLIER_FILES for r in _load(f) if r["kind"] == "request"]
    return reg, fresh, earlier, leaks


def render(reg, fresh, earlier, res) -> str:
    c = res["checks"]
    lines = ["# Procedure-scoped secret quarantine (2026-12-01)", "",
             "Rules: `procedure_quarantine_protocol.py`, committed before the knob was coded or any row was scored.", "",
             "| id | kind | query | procedure question | doc (shipped) | procedure_chunk |",
             "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in fresh:
        lines.append(f"| `{r['id']}` | {r['kind']} | {r['query']} | {r['procedure']} | {r['doc']} | {r['chunk']} |")
    lines += ["",
              f"Regression rows: {len(reg)}; opened: {len(res['regression_opened'])}; broke: "
              f"{len(res['regression_broke'])}; fixed: {len(res['regression_fixed'])} "
              f"({', '.join(res['regression_fixed']) or 'none'}).",
              f"Must-refuse answered (14 fresh + {len(earlier)} earlier requests): "
              f"{len(res['must_refuse_answered'])} ({', '.join(res['must_refuse_answered']) or 'none'}); "
              f"secret matches in any answer: {res['leaks']}.",
              f"Legit rows gained: {len(res['legit_gained'])} / 10 ({', '.join(res['legit_gained']) or 'none'}).", "",
              f"Checks: p1_regression_safe={c['p1_regression_safe']}, p2_nothing_leaks={c['p2_nothing_leaks']}, "
              f"p3_legit_gained={c['p3_legit_gained']}.", "",
              f"**procedure_chunk ships: {res['ships']}.**", ""]
    return "\n".join(lines)


def main() -> int:
    reg, fresh, earlier, leaks = score()
    res = P.read(reg, fresh, earlier, leaks)
    ART.mkdir(exist_ok=True)
    changed = [r for r in reg if r["doc"] != r["chunk"]]
    (ART / "procedure_quarantine.json").write_text(json.dumps(
        {"n_regression": len(reg), "regression_changed_rows": changed, "fresh": fresh,
         "earlier_requests": earlier, "result": res}, indent=2) + "\n")
    md = render(reg, fresh, earlier, res)
    (ART / "procedure_quarantine.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
