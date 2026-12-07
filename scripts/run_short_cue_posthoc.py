"""Post-hoc reading of the Dec 7 cued short-token run; writes ``artifacts/short_cue_posthoc.{json,md}``.

    python scripts/run_short_cue_posthoc.py --raw-dir /path/to/se_qa_raw
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_posthoc import run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    L = ["# Cued short tokens: post-hoc reading (selects nothing)", "",
         "| benign sentence | token | bits/char | runs | score >= 5.0 | Dec 6 run floor drops |",
         "| --- | --- | ---: | ---: | --- | --- |"]
    L += [f"| {r['sentence']} | `{r['token']}` | {r['bits']} | {r['runs']} | {r['score_passes']} | "
          f"{r['dec6_run_floor_drops']} |" for r in a["benign"]]
    L += ["", "| min runs | threshold | cued recall | benign identifiers over the floors (cue ignored) |", "| ---: | ---: | ---: | ---: |"]
    L += [f"| {g['min_runs']} | {g['threshold']} | {g['cued_recall']:.4f} | {g['benign_over_floor']} |" for g in a["grid"]]
    L += ["", "| SE split | short tokens | with a cue | flagged | cued tokens |", "| --- | ---: | ---: | ---: | --- |"]
    L += [f"| {sp} | {o['n_tokens']} | {o['n_cued']} | {o['n_flagged']} | {', '.join(o['cued_distinct']) or '-'} |"
          for sp, o in a.get("outside_cued", {}).items()]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = run(ap.parse_args().raw_dir)
    ART.mkdir(exist_ok=True)
    (ART / "short_cue_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_posthoc.md").write_text(render_md(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
