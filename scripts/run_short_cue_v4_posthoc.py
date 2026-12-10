"""Post-hoc reading of the Dec 10 version-shape run; writes ``artifacts/short_cue_v4_posthoc.{json,md}`` (selects nothing)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v4_posthoc import run  # noqa: E402


def _cell(c: dict) -> str:
    th = "none" if c["threshold"] is None else f"< {c['threshold']}"
    return (f"stem >= {c['stem_min']}, suffix <= {c['suffix_max']}, trailing <= {c['trail_max']}, stem score {th}: "
            f"{c['fresh_left']} fresh flags left, fresh recall {c['fresh_recall']:.4f}")


def main() -> int:
    a = run()
    (ROOT / "artifacts" / "short_cue_v4_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    g = a["grid"]
    L = ["# Dec 10 version-shape rule: post-hoc reading (selects nothing)", "",
         "Why v2's fresh benign flags escaped the frozen shape: "
         + ", ".join(f"{k} {v}" for k, v in a["reasons"].items()) + ".", "",
         "| token | kind | reason | stem bits |", "| --- | --- | --- | ---: |"]
    L += [f"| `{r['token']}` | {r['kind']} | {r['reason']} | {r['stem_bits'] if r['stem_bits'] is not None else '-'} |"
          for r in a["rows"]]
    L += ["", f"Design grid re-read on the fresh sets ({g['n_cells']} cells, {g['n_fresh_flags']} fresh v2 flags, "
          f"v2 recall {g['v2_recall_secrets']:.4f}): **{g['cells_passing_both']} cells pass both S1 and S3**.", "",
          f"- fewest flags left with recall >= 0.90: {_cell(g['fewest_left_with_recall'])}",
          f"- fewest flags left at any recall: {_cell(g['fewest_left_any'])}", ""]
    (ROOT / "artifacts" / "short_cue_v4_posthoc.md").write_text("\n".join(L))
    print(json.dumps({"reasons": a["reasons"], "grid": g}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
