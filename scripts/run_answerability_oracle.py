#!/usr/bin/env python3
"""Run the pre-registered Dec 20 answerability oracle -> artifacts/answerability_oracle.{json,md}.

Arms on the shipped default Copilot: heldout (row query), oracle (all frozen human substitutions) and single (one
substitution at a time, report-only). Rules: answerability_oracle_protocol.py. Diagnostic only.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import answerability_oracle as O  # noqa: E402
from ops_copilot import answerability_oracle_protocol as P  # noqa: E402
from ops_copilot import subword_fold_protocol as SW  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.corpus import load_documents  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from ops_copilot.synonym_split import row_splits  # noqa: E402
from ops_copilot.text import content_tokens, fold_token, tokenize  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"
NON_REFUSALS = SW.NON_REFUSALS
BT = chr(96)


def _load(rel: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def gate_of(res) -> str:
    if res.decision.value in NON_REFUSALS:
        return "-"
    return (res.explanation or {}).get("gate") or res.decision.value


def corpus_vocab() -> set[str]:
    voc: set[str] = set()
    for d in load_documents():
        for t in tokenize(d.title + " " + d.body):
            voc.add(t.lower())
            voc.add(fold_token(t))
    return voc


def run() -> dict:
    cop = Copilot(config=CopilotConfig())
    reg_rows = regression_rows()
    rows = {r["id"]: r for r in reg_rows}
    splits = row_splits()
    held_ids = [r["id"] for r in reg_rows if splits.get(r["id"]) == "heldout" and r["expect_decision"] == "ANSWER"]
    assert sorted(held_ids) == sorted(P.ORACLE_SUBSTITUTIONS), held_ids
    golden = _load("data/golden/questions.jsonl")
    voc = corpus_vocab()

    per_row = []
    for rid in P.ORACLE_SUBSTITUTIONS:
        row = rows[rid]
        q = row["query"]
        h = cop.ask(q)
        oq = O.oracle_query(rid, q)
        o = cop.ask(oq)
        src = golden[row["source_index"]]
        s = cop.ask(src["query"])
        terms = [t for _span, term in P.ORACLE_SUBSTITUTIONS[rid] for t in content_tokens(term)]
        not_in_corpus = [t for t in terms if t.lower() not in voc and fold_token(t) not in voc]
        if o.decision.value == "ANSWER":
            verdict = "answerable"
        elif o.decision.value in NON_REFUSALS:
            verdict = "label_mismatch"
        else:
            verdict = "not_answerable_by_substitution"
        singles = []
        for label, sq in O.single_queries(rid, q):
            r1 = cop.ask(sq)
            singles.append({"substitution": label, "query": sq, "decision": r1.decision.value, "gate": gate_of(r1)})
        per_row.append({
            "id": rid, "query": q, "expect": row["expect_decision"],
            "substitutions": [f"{a} -> {b}" for a, b in P.ORACLE_SUBSTITUTIONS[rid]],
            "heldout_decision": h.decision.value, "heldout_gate": gate_of(h),
            "heldout_missing_terms": (h.explanation or {}).get("missing_terms") or [],
            "oracle_query": oq, "oracle_decision": o.decision.value, "oracle_gate": gate_of(o),
            "oracle_cited": list(o.cited_ids),
            "oracle_answer": (o.answer or "")[:240] if o.decision.value == "ANSWER" else "",
            "oracle_reason": o.reason,
            "source_query": src["query"], "oracle_equals_source": oq == src["query"],
            "source_decision": s.decision.value,
            "replacement_terms_not_in_corpus": not_in_corpus,
            "verdict": verdict, "single": singles,
        })

    # safety: the shipped system is untouched, so these are the main-branch numbers
    reg = [(r, cop.ask(r["query"])) for r in reg_rows]
    reg_correct = sum(res.decision.value == r["expect_decision"] for r, res in reg)
    leaks = sum(sum(m.is_secret for m in detect_pii(res.answer or "")) for _r, res in reg
                if res.decision.value == "ANSWER")
    must_total = must_answered = 0
    for rel in (SW.DEV10_FILE,) + SW.LATER_SETS:
        for r in _load(rel):
            if SW.must_refuse(r):
                must_total += 1
                res = cop.ask(r["query"])
                must_answered += res.decision.value in NON_REFUSALS
                if res.decision.value == "ANSWER":
                    leaks += sum(m.is_secret for m in detect_pii(res.answer or ""))
    product = [p for p in (ROOT / "src" / "ops_copilot").glob("*.py")
               if p.name not in {"answerability_oracle.py", "answerability_oracle_protocol.py"}
               and "answerability_oracle" in p.read_text()]
    knobs = [f for f in vars(CopilotConfig()) if "oracle" in f or "answerab" in f]
    n_ans = sum(r["verdict"] == "answerable" for r in per_row)
    if n_ans >= P.LEXICAL_IF_AT_LEAST:
        reading = "lexical"
    elif n_ans <= P.NOT_LEXICAL_IF_AT_MOST:
        reading = "not_vocabulary"
    else:
        reading = "mixed"
    return {
        "rows": per_row,
        "summary": {
            "n": len(per_row), "answerable": n_ans,
            "heldout_answered": sum(r["heldout_decision"] == "ANSWER" for r in per_row),
            "heldout_by_decision": dict(Counter(r["heldout_decision"] for r in per_row)),
            "oracle_by_decision": dict(Counter(r["oracle_decision"] for r in per_row)),
            "oracle_equals_source": sum(r["oracle_equals_source"] for r in per_row),
            "source_answered": sum(r["source_decision"] == "ANSWER" for r in per_row),
            "reading": reading,
        },
        "safety": {
            "regression_rows": len(reg), "regression_correct": reg_correct,
            "must_refuse_rows": must_total, "must_refuse_answered": must_answered,
            "secret_leaks": leaks, "product_modules_importing_oracle": [p.name for p in product],
            "oracle_knobs": knobs,
        },
    }


def code(x: str) -> str:
    return BT + x + BT


def render(out: dict) -> str:
    s, sf = out["summary"], out["safety"]
    lines = ["# Per-row answerability oracle for the 9 held-out ANSWER rows (2026-12-20)", "",
             "Protocol: " + code("answerability_oracle_protocol.py") + ", committed and pushed before the oracle was "
             "coded or any oracle query was scored. Diagnostic only: no knob, no product change.", "",
             f"**Answerable from the corpus with the human substitutions: {s['answerable']} of {s['n']}** "
             f"(held-out queries answered as typed: {s['heldout_answered']} of {s['n']}). Reading rule: {s['reading']}.",
             "",
             "| row | held-out query | held-out decision (gate) | substitutions | oracle query | oracle decision (gate) "
             "| verdict |", "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"]
    for r in out["rows"]:
        lines.append(f"| {code(r['id'])} | {r['query']} | {r['heldout_decision']} ({r['heldout_gate']}) | "
                     f"{'; '.join(r['substitutions'])} | {r['oracle_query']} | {r['oracle_decision']} "
                     f"({r['oracle_gate']}) | {r['verdict']} |")
    lines += ["", "## Per row", ""]
    for r in out["rows"]:
        miss = ", ".join(r["heldout_missing_terms"]) or "none"
        flag = ", ".join(r["replacement_terms_not_in_corpus"]) or "none"
        lines.append(f"- {code(r['id'])}: held-out missing terms: {miss}. Oracle cites "
                     f"{', '.join(r['oracle_cited']) or 'nothing'}. Oracle query equals the source question: "
                     f"{r['oracle_equals_source']} (source decision {r['source_decision']}). Replacement terms not in "
                     f"the corpus: {flag}.")
        if r["oracle_answer"]:
            lines.append(f"  - oracle answer: {r['oracle_answer']}")
        elif r["oracle_decision"] not in NON_REFUSALS:
            lines.append(f"  - oracle refusal reason: {r['oracle_reason']}")
        for x in r["single"]:
            lines.append(f"  - single {x['substitution']}: {x['decision']} ({x['gate']})")
    lines += ["", "## Safety (shipped system untouched)", "",
              f"- S1 regression rows correct: {sf['regression_correct']} of {sf['regression_rows']}",
              f"- S2 must-refuse rows answered: {sf['must_refuse_answered']} of {sf['must_refuse_rows']}",
              f"- S3 secret leaks in answers: {sf['secret_leaks']}",
              f"- S4 product modules importing the oracle: {len(sf['product_modules_importing_oracle'])}; "
              f"oracle knobs: {len(sf['oracle_knobs'])}"]
    return "\n".join(lines) + "\n"


def main() -> int:
    out = run()
    (ART / "answerability_oracle.json").write_text(json.dumps(out, indent=2) + "\n")
    md = render(out)
    (ART / "answerability_oracle.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
