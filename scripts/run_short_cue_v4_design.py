"""Design reading on spent data for the Dec 10 version-shape rule; writes ``artifacts/short_cue_v4_design.{json,md}``.

    python scripts/run_short_cue_v4_design.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v4_design import DESIGN_MIN_RECALL, run  # noqa: E402


def _cell(r: dict) -> str:
    th = "none" if r["threshold"] is None else f"< {r['threshold']}"
    return (f"stem >= {r['stem_min']}, suffix <= {r['suffix_max']}, trailing digits <= {r['trail_max']}, "
            f"stem score {th}: removes {r['flags_removed']} of the spent flags, loses {r['pos_lost']} design "
            f"positives (recall {r['recall']:.4f})")


def main() -> int:
    a = run()
    (ROOT / "artifacts" / "short_cue_v4_design.json").write_text(json.dumps(a, indent=2) + "\n")
    L = ["# Version-shape signal: design reading on spent data (Dec 10)", "",
         f"Spent benign identifiers: {a['n_spent']}; Dec 8's v2 flags {len(a['spent_v2_flags'])} of them. "
         f"Design seed {a['design_seed']}: v2 recall {a['v2_recall']:.4f} of {a['n_design']:,} secrets.", "",
         f"Grid: {a['n_cells']} cells; selection = most flags removed with design recall >= {DESIGN_MIN_RECALL}.", "",
         f"**Selected:** {_cell(a['selected'])}.", "",
         "Removed: " + ", ".join(f"`{t}`" for t in a["selected"]["removed"]), "",
         "Left: " + ", ".join(f"`{t}`" for t in a["left_after_selected"]), "",
         f"Shape alone (no stem score), widest cell: {_cell(a['shape_only_max_removed'])}.", "",
         f"Shape alone, best-recall cell: {_cell(a['best_no_score'])}.", ""]
    (ROOT / "artifacts" / "short_cue_v4_design.md").write_text("\n".join(L))
    print(json.dumps({k: a[k] for k in ("v2_recall", "left_after_selected")} | {"selected": _cell(a["selected"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
