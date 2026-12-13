"""Post-hoc reading of the Dec 13 context run; writes ``artifacts/short_cue_v5_posthoc.{json,md}`` (selects nothing).

    python scripts/run_short_cue_v5_posthoc.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v5_posthoc import run  # noqa: E402

ART = ROOT / "artifacts"


def main() -> int:
    a = run(json.loads((ART / "short_cue_v5.json").read_text()))
    (ART / "short_cue_v5_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    L = ["# Dec 13 context rule: post-hoc reading (selects nothing; the sets are spent)", "",
         "Word right before each fresh benign flag v5 kept: "
         + ", ".join(f"`{s}` ({w})" for s, w in a["left_word_before"].items()), "",
         "Fresh paste templates v5 lost: " + ", ".join(f"`{t}`" for t in a["lost_templates"]), "",
         "Reading, not a pick: a hit only when the cue word is right before the token (`adjacent`).", "",
         "| set | n | v2 | v5 | adjacent |", "| --- | ---: | ---: | ---: | ---: |"]
    for k in ("p1", "p3"):
        r = a[k]
        L.append(f"| {k} recall | {r['n']} | {r['rate_v2']:.4f} | {r['rate_v5']:.4f} | {r['rate_adjacent']:.4f} |")
    for k in ("n2", "n2_prep", "n2_other", "hashes"):
        r = a[k]
        L.append(f"| {k} changed | {r['n']} | {len(r['v2'])} | {len(r['v5'])} | {len(r['adjacent'])} |")
    L += ["", "Templates `adjacent` loses on P1: " + ", ".join(f"`{t}`" for t in a["p1"]["adjacent_lost"]), "",
          "Templates `adjacent` loses on P3: " + ", ".join(f"`{t}`" for t in a["p3"]["adjacent_lost"]), ""]
    (ART / "short_cue_v5_posthoc.md").write_text("\n".join(L))
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
