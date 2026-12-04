#!/usr/bin/env python3
"""Post-hoc reading of the Dec 4 stem-grounding run (selects nothing; written after the verdict).

-> artifacts/stem_grounding_posthoc.{json,md}. For every fresh legit row the stem arm still refuses:
the refusing gate and the source-page miss, classed as ``stem_rule_miss`` (a missed word whose
inflection is on the page but the frozen stem does not join them), ``everyday_word`` (no form of the
word is on the page) or ``none`` (grounding against the source page passes; another gate or a
retrieval choice refused). For the broken regression rows and the newly answered trap: the cited
docs under each arm.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot.text import content_tokens  # noqa: E402
from run_stem_grounding_protocol import ARMS, arms  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"


def _shares_prefix(word: str, page_words: set[str], n: int = 5) -> bool:
    """Some page word shares the first ``n`` letters (an inflection the stem did not join)."""
    return len(word) >= n and any(w[:n] == word[:n] for w in page_words if len(w) >= n)


def read() -> dict:
    run = json.loads((ART / "stem_grounding.json").read_text())
    cs = arms()
    fresh = {r["id"]: r for r in run["fresh"]}
    legit = []
    for rid, m in run["missing_vs_source"].items():
        r = fresh[rid]
        if r["stem"] == "ANSWER":
            continue
        chunk = [c for c in cs["shipped"].corpus.chunks if c.doc_id == r["source_doc"]]
        page = set(content_tokens(" ".join(f"{c.title} {c.text}" for c in chunk)))
        miss = m["stem"]
        cls = "none" if not miss else ("stem_rule_miss" if any(_shares_prefix(w, page) for w in miss)
                                       else "everyday_word")
        ans = cs["stem"].ask(r["query"])
        legit.append({"id": rid, "query": r["query"], "stem": r["stem"], "missing": miss, "class": cls,
                      "cited": list(ans.cited_ids or []), "retrieved": [h.doc_id for h in ans.retrieved][:3]})
    q = {r["id"]: r["query"] for r in regression_rows()}
    q.update({r["id"]: r["query"] for r in run["fresh"]})
    changed_ids = [r["id"] for r in run["regression_changed_rows"]] + ["st-07"]
    changed = []
    for rid in changed_ids:
        out = {"id": rid, "query": q[rid]}
        for k in ARMS:
            a = cs[k].ask(q[rid])
            out[k] = {"decision": a.decision.value, "cited": list(a.cited_ids or []),
                      "retrieved": [h.doc_id for h in a.retrieved][:3]}
        changed.append(out)
    return {"legit_still_refused": legit, "changed": changed}


def render(p: dict) -> str:
    lines = ["# Stem grounding post-hoc (2026-12-04; selects nothing)", "",
             "| id | query | stem decision | missing vs source page | class | top retrieved |",
             "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in p["legit_still_refused"]:
        lines.append(f"| `{r['id']}` | {r['query']} | {r['stem']} | {', '.join(r['missing']) or '-'} | {r['class']} | "
                     f"{', '.join(r['retrieved'])} |")
    lines += ["", "| id | query | shipped (cited) | stem (cited) |", "| :--- | :--- | :--- | :--- |"]
    for r in p["changed"]:
        s, t = r["shipped"], r["stem"]
        lines.append(f"| `{r['id']}` | {r['query']} | {s['decision']} ({', '.join(s['cited']) or '-'}) | "
                     f"{t['decision']} ({', '.join(t['cited']) or '-'}; retrieved {', '.join(t['retrieved'])}) |")
    return "\n".join(lines) + "\n"


def main() -> int:
    p = read()
    (ART / "stem_grounding_posthoc.json").write_text(json.dumps(p, indent=2) + "\n")
    md = render(p)
    (ART / "stem_grounding_posthoc.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
