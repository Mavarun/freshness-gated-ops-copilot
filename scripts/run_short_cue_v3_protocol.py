"""Run the Dec 9 pre-registered name-stem protocol once and write ``artifacts/short_cue_v3.{json,md}``.

    python scripts/run_short_cue_v3_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for S2 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_cue_v3_protocol as V  # noqa: E402
from ops_copilot.short_cue_v3_eval import run  # noqa: E402

ART = ROOT / "artifacts"
ARMS = ("shipped", "v2", "v3", "v3_train_only")


def render_md(a: dict) -> str:
    p1, p2, out, res = a["cued"], a["uncued"], a["outside"], a["result"]
    L = ["# Short secrets after a credential word: Dec 9 pre-registered name-stem rule", "",
         f"Frozen rule: Dec 8's v2 plus the known-name-stem exclusion. Fresh seed {V.V3_TEST_SEED}, "
         f"{V.N_PER_FAMILY} per family.", "",
         "| set | rows | " + " | ".join(ARMS) + " |", "| --- | ---: |" + " ---: |" * len(ARMS)]
    for p in (p1, p2):
        L.append(f"| {p['set']} | {p['n']} | " + " | ".join(f"{p['rate_' + k]:.4f}" for k in ARMS) + " |")
    L += ["", "| P1 family | n | " + " | ".join(ARMS) + " |", "| --- | ---: |" + " ---: |" * len(ARMS)]
    L += [f"| {f} | {r['n']} | " + " | ".join(str(r['caught_' + k]) for k in ARMS) + " |"
          for f, r in p1["by_family"].items()]
    L += ["", f"P1 distinct secrets missed by v3: {p1['n_secrets_missed']} of 300; e.g. "
          + ", ".join(f"`{s}`" for s in p1["missed_examples"]), "",
          f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} letter+digit 8-11 character "
          f"tokens flagged (**{out['rate']:.4f}**, bar <= {V.V3_MAX_OUTSIDE_FPR}); {out['n_cued']} carry a cue.", ""]
    for key, title in (("benign", f"Fresh benign cued sentences (S3, bar <= {V.V3_MAX_BENIGN_FLAGS} for v3)"),
                       ("hashes", "Cued short commit hashes (report only)"),
                       ("dec7_spent", "Dec 7's 20 spent sentences (report only)"),
                       ("dec8_spent", "Dec 8's 64 spent sentences (report only)")):
        b = a[key]
        L += [f"{title}: v2 {len(b['v2'])}, **v3 {len(b['v3'])}**, train-stems-only {len(b['v3_train_only'])} "
              f"of {b['n']} changed", ""] + [f"- v3: `{s}`" for s in b["v3"]] + [""]
    L += ["| queries / repo text | n | changed |", "| --- | ---: | ---: |"]
    L += [f"| {k} | {r['n']} | {len(r['changed'])} |" for k, r in a["over_redaction"].items()]
    L += ["", "| check | holds |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in res["checks"].items()]
    L += ["", f"**Ships: {res['ships']}**", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = run(ap.parse_args().raw_dir)
    ART.mkdir(exist_ok=True)
    (ART / "short_cue_v3.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_v3.md").write_text(render_md(a))
    print(json.dumps({"cued": {k: a["cued"]["rate_" + k] for k in ARMS}, "outside": a["outside"]["rate"],
                      "benign": {k: len(a["benign"][k]) for k in ARMS[1:]},
                      "hashes": len(a["hashes"]["v3"]), "dec8": len(a["dec8_spent"]["v3"]), **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
