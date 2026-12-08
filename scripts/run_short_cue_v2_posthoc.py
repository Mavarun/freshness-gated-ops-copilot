"""Post-hoc reading of the Dec 8 run; writes ``artifacts/short_cue_v2_posthoc.{json,md}`` (offline).

    python scripts/run_short_cue_v2_posthoc.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v2_posthoc import run  # noqa: E402

ART = ROOT / "artifacts"


def render_md(a: dict) -> str:
    L = ["# Cued short tokens, Dec 8: post-hoc reading (selects nothing; the 64 sentences are spent)", "",
         "| kind | token | bits/char | runs | over both floors |", "| --- | --- | ---: | ---: | --- |"]
    L += [f"| {r['kind']} | `{r['token']}` | {r['bits']} | {r['runs']} | {r['over_floors']} |" for r in a["benign"]]
    L += ["", "| min runs | threshold | cued recall (seed 8080) | benign identifiers over the floors (of 64) |",
          "| ---: | ---: | ---: | ---: |"]
    L += [f"| {g['min_runs']} | {g['threshold']} | {g['cued_recall']:.4f} | {g['benign_over_floors']} |" for g in a["grid"]]
    L += ["", f"Cells with recall >= 0.90 and <= 3 benign over the floors: {len(a['cells_passing_both'])}", ""]
    return "\n".join(L)


def main() -> int:
    a = run()
    ART.mkdir(exist_ok=True)
    (ART / "short_cue_v2_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    (ART / "short_cue_v2_posthoc.md").write_text(render_md(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
