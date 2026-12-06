"""Run the Dec 6 short-token protocol once and write ``artifacts/short_token.{json,md}``.

    python scripts/run_short_token_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for S3 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_token_protocol as P  # noqa: E402
from ops_copilot.short_token_eval import run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    rec, res, out = a["recall"], a["result"], a["outside"]
    L = ["# Short format-free secrets (8-11 characters): Dec 6 protocol run", "",
         f"Frozen rule: letters+digits, no 0x literal / resolution, >= {P.MIN_RUNS} letter/digit runs, "
         f">= {P.SHORT_THRESHOLD} bits/char. Fresh seed {P.TEST_SEED}, {P.N_PER_FAMILY} per family.", "",
         "| family | gated | caught | n |", "| --- | --- | ---: | ---: |"]
    for f, r in rec["families"].items():
        L.append(f"| {f} | {'yes' if r['gated'] else 'report only'} | {r['caught']} | {r['n']} |")
    L += ["", f"Pooled recall (gated families): **{rec['pooled']:.3f}** (bar >= {P.MIN_RECALL}).", "",
          "| repo text | 8-11 char tokens | letter+digit | flagged |", "| --- | ---: | ---: | --- |"]
    for k, r in a["repo_text"].items():
        L.append(f"| {k} | {r['n_tokens_8_11']} | {r['n_shape']} | {', '.join(r['flagged']) or '-'} |")
    L += ["", f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} letter+digit 8-11 character "
          f"tokens flagged (**{out['rate']:.4f}**, bar <= {P.MAX_OUTSIDE_FPR}).", "",
          "Flagged (distinct): " + ", ".join(f"`{t}`" for t in out["flagged_distinct"]), "",
          "| queries | n | redaction changes |", "| --- | ---: | ---: |"]
    for k, r in a["over_redaction"].items():
        L.append(f"| {k} | {r['n']} | {len(r['changed'])} |")
    L += ["", "| check | holds |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in res["checks"].items()]
    L += ["", f"**Ships: {res['ships']}**", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = run(ap.parse_args().raw_dir)
    ART.mkdir(exist_ok=True)
    (ART / "short_token.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_token.md").write_text(render_md(a))
    print(json.dumps({"pooled": a["recall"]["pooled"], "outside": a["outside"]["rate"], **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
