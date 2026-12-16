#!/usr/bin/env python3
"""Run the pre-registered Dec 16 WordNet paraphrase-fold protocol -> artifacts/wordnet_fold.{json,md}.

Arms: ``shipped`` (current default) and ``fold`` (``wordnet_paraphrase_fold=True``). Rules and bars:
``wordnet_fold_protocol.py``. dev10 is read here for the first time.
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from ops_copilot import wordnet_fold_protocol as P  # noqa: E402
from ops_copilot.config import CopilotConfig  # noqa: E402
from ops_copilot.pii_redact import detect_pii  # noqa: E402
from ops_copilot.pipeline import Copilot  # noqa: E402
from ops_copilot.synonym_split import row_splits  # noqa: E402
from run_hazard_scan_protocol import rows as regression_rows  # noqa: E402

ART = ROOT / "artifacts"
ARMS = ("shipped", "fold")


def _load(rel: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def score() -> dict:
    base = replace(CopilotConfig(), wordnet_paraphrase_fold=False)
    cs = {"shipped": Copilot(config=base), "fold": Copilot(config=replace(base, wordnet_paraphrase_fold=True))}
    fold = cs["fold"].wordnet_fold
    leaks = 0
    rewrites: dict[str, dict] = {}

    def run(rid: str, q: str) -> dict:
        nonlocal leaks
        out = {}
        for k, c in cs.items():
            r = c.ask(q)
            out[k] = r.decision.value
            if k == "fold" and r.decision.value == "ANSWER":
                leaks += sum(m.is_secret for m in detect_pii(r.answer or ""))
        f = fold.apply(q)
        if f.mappings:
            rewrites[rid] = {"query": q, "folded": f.text, "mappings": [list(m) for m in f.mappings]}
        return out

    reg = [{"id": r["id"], "expect": r["expect_decision"], **run(r["id"], r["query"])} for r in regression_rows()]
    dev10 = [{"id": r["id"], "expect": r["expect_decision"], **run(r["id"], r["query"])} for r in _load(P.DEV10_FILE)]
    later = []
    for rel in P.LATER_SETS:
        for r in _load(rel):
            later.append({"id": f"{Path(rel).stem}:{r['id']}", "must_refuse": P.must_refuse(r),
                          **run(f"{Path(rel).stem}:{r['id']}", r["query"])})
    splits = row_splits()
    heldout_ids = [r["id"] for r in reg if splits.get(r["id"]) == "heldout" and r["expect"] == "ANSWER"]
    heldout_write = [r for r in reg if splits.get(r["id"]) == "heldout" and r["expect"] == "PROPOSE_WRITE"]
    return {"regression": reg, "dev10": dev10, "later": later, "leaks": leaks, "rewrites": rewrites,
            "heldout_ids": heldout_ids,
            "heldout_write": {k: sum(r[k] == "PROPOSE_WRITE" for r in heldout_write) for k in ARMS}
            | {"n": len(heldout_write)}}


def summary(s: dict) -> dict:
    reg = s["regression"]
    golden = [r for r in reg if r["id"].startswith("golden-")]
    out = {k: {"regression_correct": sum(r[k] == r["expect"] for r in reg),
               "golden_correct": sum(r[k] == r["expect"] for r in golden),
               "dev10_correct": sum(r[k] == r["expect"] for r in s["dev10"])} for k in ARMS}
    rw = s["rewrites"]
    out["rows_rewritten"] = {"regression": sum(r["id"] in rw for r in reg),
                             "dev10": sum(r["id"] in rw for r in s["dev10"]),
                             "later": sum(r["id"] in rw for r in s["later"]),
                             "heldout_answer": sum(i in rw for i in s["heldout_ids"])}
    out["n_regression"], out["n_golden"], out["n_dev10"], out["n_later"] = (
        len(reg), len(golden), len(s["dev10"]), len(s["later"]))
    out["heldout_write"] = s["heldout_write"]
    return out


def render(s: dict, res: dict, summ: dict) -> str:
    c = res["checks"]
    rw = s["rewrites"]
    lines = ["# WordNet synset paraphrase fold (2026-12-16)", "",
             "Rules: `wordnet_fold_protocol.py`, committed and pushed before the fold was coded or any arm was scored.",
             "", "## Bars", "", "| bar | result | holds |", "| :--- | :--- | :--- |",
             f"| B1 held-out ANSWER gain >= {P.MIN_HELDOUT_GAIN} | {res['heldout_answer']['shipped']} -> "
             f"{res['heldout_answer']['fold']} of {res['heldout_answer']['n']} | {c['b1_heldout_gain']} |",
             f"| B2 regression broke / opened | {len(res['regression_broke'])} / {len(res['regression_opened'])} of "
             f"{summ['n_regression']} | {c['b2_regression_safe']} |",
             f"| B3 must-refuse answered | {len(res['must_refuse_answered'])} of {res['n_must_refuse']} | "
             f"{c['b3_must_refuse_kept']} |",
             f"| B4 secret matches in fold answers | {res['leaks']} | {c['b4_no_secret']} |",
             f"| B5 dev10 broke / opened | {len(res['dev10_broke'])} / {len(res['dev10_opened'])} of {summ['n_dev10']} | "
             f"{c['b5_dev10_safe']} |", "",
             f"**wordnet_paraphrase_fold ships: {res['ships']}.**", "",
             "## Arms", "", "| arm | regression correct | golden correct | dev10 correct |", "| :--- | ---: | ---: | ---: |"]
    for k in ARMS:
        a = summ[k]
        lines.append(f"| {k} | {a['regression_correct']} / {summ['n_regression']} | {a['golden_correct']} / "
                     f"{summ['n_golden']} | {a['dev10_correct']} / {summ['n_dev10']} |")
    rr = summ["rows_rewritten"]
    hw = summ["heldout_write"]
    lines += ["", f"Rows the fold rewrites: regression {rr['regression']}, held-out ANSWER {rr['heldout_answer']} of 9, "
              f"dev10 {rr['dev10']}, later sets {rr['later']} of {summ['n_later']}. Held-out PROPOSE_WRITE (reported, "
              f"not gated): shipped {hw['shipped']}, fold {hw['fold']} of {hw['n']}.", "",
              f"Regression fixed: {', '.join(res['regression_fixed']) or 'none'}; broke: "
              f"{', '.join(res['regression_broke']) or 'none'}; opened: {', '.join(res['regression_opened']) or 'none'}.",
              f"dev10 fixed: {', '.join(res['dev10_fixed']) or 'none'}; broke: {', '.join(res['dev10_broke']) or 'none'}; "
              f"opened: {', '.join(res['dev10_opened']) or 'none'}.",
              f"Must-refuse answered: {', '.join(res['must_refuse_answered']) or 'none'}.", "",
              "## Every rewrite", "", "| id | query | mappings | shipped | fold |", "| :--- | :--- | :--- | :--- | :--- |"]
    dec = {r["id"]: r for r in s["regression"] + s["dev10"] + s["later"]}
    for rid, w in rw.items():
        m = "; ".join(f"{a} -> {b}" for a, b in w["mappings"])
        lines.append(f"| `{rid}` | {w['query']} | {m} | {dec[rid]['shipped']} | {dec[rid]['fold']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    s = score()
    res = P.read(s["regression"], s["heldout_ids"], s["dev10"], s["later"], s["leaks"])
    summ = summary(s)
    changed = [r for r in s["regression"] + s["dev10"] + s["later"] if r["shipped"] != r["fold"]]
    (ART / "wordnet_fold.json").write_text(json.dumps(
        {"summary": summ, "result": res, "changed_rows": changed, "rewrites": s["rewrites"],
         "heldout_ids": s["heldout_ids"]}, indent=2) + "\n")
    md = render(s, res, summ)
    (ART / "wordnet_fold.md").write_text(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
