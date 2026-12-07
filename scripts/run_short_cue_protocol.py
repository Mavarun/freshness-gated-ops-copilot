"""Run the Dec 7 cued short-token protocol once and write ``artifacts/short_cue.{json,md}``.

    python scripts/run_short_cue_protocol.py --raw-dir /path/to/se_qa_raw

Needs the pinned Stack Exchange raw pages for C2 (see ``scripts/fetch_stackexchange_qa.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import short_cue_protocol as C  # noqa: E402
from ops_copilot.short_cue_eval import run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    p1, p2, out, ben, res = a["cued"], a["uncued"], a["outside"], a["benign"], a["result"]
    L = ["# Short secrets after a credential word: Dec 7 protocol run", "",
         f"Frozen rule: Dec 6 shape, >= {C.CUE_THRESHOLD} bits/char, a credential word among the "
         f"{C.CUE_WINDOW} tokens before. Fresh seed {C.TEST_SEED}, {C.N_PER_FAMILY} per family.", "",
         "| set | rows | caught (shipped) | caught (cue on) |", "| --- | ---: | ---: | ---: |"]
    for p in (p1, p2):
        L.append(f"| {p['set']} | {p['n']} | {p['rate_shipped']:.4f} | {p['rate_cued']:.4f} |")
    L += ["", "| P1 family | n | shipped | cue on |", "| --- | ---: | ---: | ---: |"]
    L += [f"| {f} | {r['n']} | {r['caught_shipped']} | {r['caught_cued']} |" for f, r in p1["by_family"].items()]
    L += ["", "| P1 template | shipped | cue on |", "| --- | ---: | ---: |"]
    L += [f"| `{t}` | {r['caught_shipped']} | {r['caught_cued']} |" for t, r in p1["by_template"].items()]
    L += ["", f"Stack Exchange test split: {out['n_flagged']} of {out['n_tokens']} letter+digit 8-11 character "
          f"tokens flagged (**{out['rate']:.4f}**, bar <= {C.MAX_OUTSIDE_FPR}); {out['n_cued']} carry a cue.",
          "", "Cued (distinct): " + (", ".join(f"`{t}`" for t in out["cued_distinct"]) or "-"),
          "", "Flagged (distinct): " + (", ".join(f"`{t}`" for t in out["flagged_distinct"]) or "-"), "",
          f"Benign cued sentences changed: {len(ben['changed'])} of {ben['n']} (bar <= {C.MAX_BENIGN_FLAGS})", ""]
    L += [f"- `{s}`" for s in ben["changed"]]
    L += ["", "| queries / repo text | n | changed |", "| --- | ---: | ---: |"]
    L += [f"| {k} | {r['n']} | {len(r['changed'])} |" for k, r in a["over_redaction"].items()]
    L += ["", "| check | holds |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in res["checks"].items()]
    L += ["", f"**Ships: {res['ships']}**", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = run(ap.parse_args().raw_dir)
    ART.mkdir(exist_ok=True)
    (ART / "short_cue.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue.md").write_text(render_md(a))
    print(json.dumps({"cued": a["cued"]["rate_cued"], "outside": a["outside"]["rate"],
                      "benign": len(a["benign"]["changed"]), **a["result"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
