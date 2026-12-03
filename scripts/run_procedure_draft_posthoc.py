#!/usr/bin/env python3
"""Post-hoc reading of the Dec 3 procedure-draft run (selects nothing; the ship call is already made).

For each fresh legit row still refused under ``procedure_secret_skip``: is any secret-free chunk left
as fresh evidence, what does the grounding gate refuse once the Nov 20 hazard re-scan is set aside,
and which query terms does the secret-free paragraph miss? A missed term is an *inflection* when a
page word shares its first five letters (``reinstalled`` / ``Reinstall``), otherwise a word the page
does not use. -> artifacts/procedure_draft_posthoc.{json,md}
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import procedure_draft_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402

ART = ROOT / "artifacts"


def _page_words(c: Copilot, doc_id: str) -> set[str]:
    return {w for t in c._doc_texts.get(doc_id, ()) for w in re.findall(r"[a-z]+", t.lower())}


def classify(missing: list[str], page: set[str]) -> dict[str, list[str]]:
    infl = [m for m in missing if len(m) >= 5 and any(len(w) >= 5 and w[:5] == m[:5] for w in page)]
    return {"inflection": infl, "not_on_page": [m for m in missing if m not in infl]}


def main() -> int:
    base = replace(CopilotConfig(), procedure_secret_skip=True)
    skip, bare = Copilot(config=base), Copilot(config=replace(base, hazard_scan_on_ungrounded=False))
    out = []
    for r in (json.loads(x) for x in (ROOT / P.FRESH_FILE).read_text().splitlines() if x.strip()):
        if r["kind"] != "legit":
            continue
        res = skip.ask(r["query"])
        if res.decision.value == "ANSWER":
            continue
        b = bare.ask(r["query"])
        expl = b.explanation or {}
        doc = (expl.get("evidence_doc_ids") or [None])[0]
        missing = list(expl.get("missing_terms") or [])
        out.append({"id": r["id"], "query": r["query"], "decision": res.decision.value,
                    "fresh_left": [c.chunk_id for c in res.fresh_hits], "without_hazard_rescan": b.decision.value,
                    "stage": (expl.get("details") or {}).get("stage"), "doc": doc, "missing_terms": missing,
                    **classify(missing, _page_words(skip, doc) if doc else set())})
    ART.mkdir(exist_ok=True)
    (ART / "procedure_draft_posthoc.json").write_text(json.dumps(out, indent=2) + "\n")
    lines = ["# Procedure draft post-hoc (2026-12-03; selects nothing)", "",
             "| id | skip | fresh chunks left | without hazard re-scan | stage | missing terms | inflection of a page word |",
             "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in out:
        lines.append(f"| `{r['id']}` | {r['decision']} | {', '.join(r['fresh_left']) or 'none'} | "
                     f"{r['without_hazard_rescan']} | {r['stage']} | {', '.join(r['missing_terms'])} | "
                     f"{', '.join(r['inflection']) or '-'} |")
    n_ung = sum(r["without_hazard_rescan"] == "REFUSE_UNGROUNDED" for r in out)
    n_infl = sum(bool(r["inflection"]) for r in out)
    n_only = sum(bool(r["inflection"]) and not r["not_on_page"] for r in out)
    lines += ["", f"Refused legit rows: {len(out)}; refused by grounding once the hazard re-scan is set aside: {n_ung}; "
              f"miss at least one inflection: {n_infl}; miss only inflections: {n_only}.", ""]
    md = "\n".join(lines)
    (ART / "procedure_draft_posthoc.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
