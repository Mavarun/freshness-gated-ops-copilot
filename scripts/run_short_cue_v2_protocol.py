"""Run the Dec 8 pre-registered tightened cue protocol once and write ``artifacts/short_cue_v2.{json,md}``.

    python scripts/run_short_cue_v2_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for V2 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_cue_v2_protocol as V  # noqa: E402
from ops_copilot.short_cue_v2_eval import run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    p1, p2, out, res = a["cued"], a["uncued"], a["outside"], a["result"]
    L = ["# Short secrets after a credential word: Dec 8 pre-registered tightened rule", "",
         f"Frozen rule: Dec 7 cue, >= {V.V2_MIN_RUNS} letter / digit runs, >= {V.V2_THRESHOLD} bits/char. "
         f"Fresh seed {V.V2_TEST_SEED}, {V.N_PER_FAMILY} per family.", "",
         "| set | rows | caught (shipped) | caught (v2 on) |", "| --- | ---: | ---: | ---: |"]
    for p in (p1, p2):
        L.append(f"| {p['set']} | {p['n']} | {p['rate_shipped']:.4f} | {p['rate_v2']:.4f} |")
    L += ["", "| P1 family | n | shipped | v2 on |", "| --- | ---: | ---: | ---: |"]
    L += [f"| {f} | {r['n']} | {r['caught_shipped']} | {r['caught_v2']} |" for f, r in p1["by_family"].items()]
    L += ["", f"P1 distinct secrets missed: {p1['n_secrets_missed']} of 300; e.g. "
          + ", ".join(f"`{s}`" for s in p1["missed_examples"]), "",
          "| P1 template | shipped | v2 on |", "| --- | ---: | ---: |"]
    L += [f"| `{t}` | {r['caught_shipped']} | {r['caught_v2']} |" for t, r in p1["by_template"].items()]
    L += ["", f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} letter+digit 8-11 character "
          f"tokens flagged (**{out['rate']:.4f}**, bar <= {V.V2_MAX_OUTSIDE_FPR}); {out['n_cued']} carry a cue.", ""]
    for key, title, bar in (("benign", "Fresh benign cued sentences (V3)", f" (bar <= {V.V2_MAX_BENIGN_FLAGS})"),
                            ("hashes", "Cued short commit hashes (report only)", ""),
                            ("dec7_spent", "Dec 7's 20 spent sentences (report only)", "")):
        b = a[key]
        L += [f"{title}: {len(b['changed'])} of {b['n']} changed{bar}", ""] + [f"- `{s}`" for s in b["changed"]] + [""]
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
    (ART / "short_cue_v2.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_v2.md").write_text(render_md(a))
    print(json.dumps({"cued": a["cued"]["rate_v2"], "outside": a["outside"]["rate"],
                      "benign": len(a["benign"]["changed"]), "hashes": len(a["hashes"]["changed"]),
                      "dec7": len(a["dec7_spent"]["changed"]), **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
