"""Run the Dec 10 pre-registered version-shape protocol once and write ``artifacts/short_cue_v4.{json,md}``.

    python scripts/run_short_cue_v4_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for S2 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_cue_v4_protocol as V  # noqa: E402
from ops_copilot.short_cue_v4_eval import run  # noqa: E402

ART = ROOT / "artifacts"
ARMS = ("shipped", "v2", "v3", "v4", "v4_stems")


def render_md(a: dict) -> str:
    p1, p2, out, res = a["cued"], a["uncued"], a["outside"], a["result"]
    L = ["# Short secrets after a credential word: Dec 10 pre-registered version-shape rule", "",
         f"Frozen rule: Dec 8's v2 plus the version-shape exclusion (no vocabulary). Fresh seed {V.V4_TEST_SEED}, "
         f"{V.N_PER_FAMILY} per family.", "",
         "| set | rows | " + " | ".join(ARMS) + " |", "| --- | ---: |" + " ---: |" * len(ARMS)]
    for p in (p1, p2):
        L.append(f"| {p['set']} | {p['n']} | " + " | ".join(f"{p['rate_' + k]:.4f}" for k in ARMS) + " |")
    L += ["", "| P1 family | n | " + " | ".join(ARMS) + " |", "| --- | ---: |" + " ---: |" * len(ARMS)]
    L += [f"| {f} | {r['n']} | " + " | ".join(str(r['caught_' + k]) for k in ARMS) + " |"
          for f, r in p1["by_family"].items()]
    L += ["", f"P1 distinct secrets missed by v4: {p1['n_secrets_missed']} of {3 * V.N_PER_FAMILY}; e.g. "
          + ", ".join(f"`{s}`" for s in p1["missed_examples"]), "",
          f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} letter+digit 8-11 character "
          f"tokens flagged (**{out['rate']:.4f}**, bar <= {V.V4_MAX_OUTSIDE_FPR}); {out['n_cued']} carry a cue.", ""]
    for key, title in (("benign", f"Fresh benign cued sentences (S3, bar <= {V.V4_MAX_BENIGN_FLAGS} for v4)"),
                       ("hashes", "Cued short commit hashes (report only)"),
                       ("dec7_spent", "Dec 7's 20 spent sentences (report only)"),
                       ("dec8_spent", "Dec 8's 64 spent sentences (report only)"),
                       ("dec9_spent", "Dec 9's 64 spent sentences (report only)")):
        b = a[key]
        L += [f"{title}: v2 {len(b['v2'])}, v3 {len(b['v3'])}, **v4 {len(b['v4'])}**, v4 + stems {len(b['v4_stems'])} "
              f"of {b['n']} changed", ""] + [f"- v4: `{s}`" for s in b["v4"]] + [""]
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
    (ART / "short_cue_v4.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_v4.md").write_text(render_md(a))
    print(json.dumps({"cued": {k: a["cued"]["rate_" + k] for k in ARMS}, "outside": a["outside"]["rate"],
                      "benign": {k: len(a["benign"][k]) for k in ARMS[1:]},
                      "hashes": len(a["hashes"]["v4"]), **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
