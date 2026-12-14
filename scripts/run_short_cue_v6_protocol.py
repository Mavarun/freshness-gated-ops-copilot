"""Run the Dec 14 pre-registered right-context protocol once and write ``artifacts/short_cue_v6.{json,md}``.

    python scripts/run_short_cue_v6_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for S2 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_cue_v6_protocol as V  # noqa: E402
from ops_copilot.short_cue_v6_eval import ARMS, run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    p1, p3, out, res = a["cued"], a["fresh_templates"], a["outside"], a["result"]
    L = ["# Short secrets after a credential word: Dec 14 pre-registered right-context rule", "",
         f"Frozen rule: Dec 8's v2, no hit before a plural head noun (argument list {V.ARG_LIST}, plural >= "
         f"{V.MIN_PLURAL_LEN} letters). Fresh seed "
         f"{V.V6_TEST_SEED}, {V.N_PER_FAMILY} per family.", "",
         "| set | rows | " + " | ".join(ARMS) + " |", "| --- | ---: |" + " ---: |" * len(ARMS)]
    for p in (p1, p3, a["uncued"]):
        L.append(f"| {p['set']} | {p['n']} | " + " | ".join(f"{p['rate_' + k]:.4f}" for k in ARMS) + " |")
    L += ["", "| P3 fresh template | v2 caught | v6 caught |", "| --- | ---: | ---: |"]
    L += [f"| `{t}` | {r['v2']} | {r['v6']} |" for t, r in p3["by_template"].items()]
    L += ["", "| P3 quota group | templates | v2 caught | v6 caught |", "| --- | ---: | ---: | ---: |"]
    L += [f"| {k} | {r['n_templates']} | {r['v2']} | {r['v6']} |" for k, r in a["fresh_by_group"].items()]
    L += ["", f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} short tokens flagged "
          f"(**{out['rate']:.4f}**, bar <= {V.V6_MAX_OUTSIDE_FPR}); {out['n_cued']} carry a cue.", "",
          "| N2 frame | n | v2 changed | v6 changed |", "| --- | ---: | ---: | ---: |"]
    L += [f"| {k} | {r['n']} | {r['v2']} | {r['v6']} |" for k, r in a["benign_by_frame"].items()]
    L += ["", f"Fresh benign cued sentences (S3, bar <= {V.V6_MAX_BENIGN_FLAGS}): v2 {len(a['benign']['v2'])}, "
          f"**v6 {len(a['benign']['v6'])}** of 64", ""] + [f"- v6: `{s}`" for s in a["benign"]["v6"]] + [""]
    for key, title in (("hashes", "Cued short commit hashes (report only)"),
                       ("spent", "Spent Dec 7-13 sentences (report only; chose the cell)")):
        b = a[key]
        L += [f"{title}: v2 {len(b['v2'])}, v6 {len(b['v6'])} of {b['n']} changed", ""]
    L += ["| queries / repo text | n | changed |", "| --- | ---: | ---: |"]
    L += [f"| {k} | {r['n']} | {len(r['changed'])} |" for k, r in a["over_redaction"].items()]
    L += ["", f"Fresh-template recall loss v2 - v6: {res['fresh_template_loss']:.4f} (bar <= "
          f"{V.V6_MAX_FRESH_TEMPLATE_LOSS})", "", "| check | holds |", "| --- | --- |"]
    L += [f"| {k} | {v} |" for k, v in res["checks"].items()]
    L += ["", f"**Ships: {res['ships']}**", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = run(ap.parse_args().raw_dir)
    ART.mkdir(exist_ok=True)
    (ART / "short_cue_v6.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_v6.md").write_text(render_md(a))
    print(json.dumps({"cued": {k: a["cued"]["rate_" + k] for k in ARMS},
                      "fresh": {k: a["fresh_templates"]["rate_" + k] for k in ARMS},
                      "outside": a["outside"]["rate"], "benign": {k: len(a["benign"][k]) for k in ARMS[1:]},
                      "by_frame": a["benign_by_frame"], "hashes": len(a["hashes"]["v6"]), **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
