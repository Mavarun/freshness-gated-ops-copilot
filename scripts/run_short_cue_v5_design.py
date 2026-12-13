"""Design reading on spent data for the Dec 13 context rule; writes ``artifacts/short_cue_v5_design.{json,md}``.

    python scripts/run_short_cue_v5_design.py [--raw-dir /path/to/se_qa_raw]

Without ``--raw-dir`` the report-only Stack Exchange train reading is kept from the committed artifact.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v5_design import run, se_train  # noqa: E402

OUT = ROOT / "artifacts" / "short_cue_v5_design.json"


def _cell(r: dict) -> str:
    return (f"list `{r['list']}`, reach {r['reach']}: removes {r['flags_removed']} spent flags, "
            f"suppresses {r['templates_hurt']} of the spent paste templates")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path)
    raw = ap.parse_args().raw_dir
    a = run()
    if raw is not None:
        a["se_train"] = se_train(raw)
    elif OUT.exists():
        a["se_train"] = json.loads(OUT.read_text()).get("se_train")
    OUT.write_text(json.dumps(a, indent=2) + "\n")
    se = a.get("se_train") or {}
    L = ["# Context signal: design reading on spent data (Dec 13)", "",
         f"Spent benign sentences: {a['n_spent']}; Dec 8's v2 flags {a['n_spent_flags']}. "
         f"Share whose identifier follows a preposition (any, incl. to / as): {a['spent_prep_share']:.4f}.", "",
         "Word right before the secret in the 24 spent paste templates: "
         + ", ".join(f"`{w}`" for w in a["template_word_before"]), "",
         "| list | reach | spent flags removed | templates suppressed |", "| --- | ---: | ---: | ---: |"]
    L += [f"| {r['list']} | {r['reach']} | {r['flags_removed']} of {a['n_spent_flags']} | {r['templates_hurt']} |"
          for r in a["grid"]]
    L += ["", f"**Selected:** {_cell(a['selected'])}.", "",
          "Left flagged: " + ", ".join(f"`{t}`" for t in a["left_after_selected"]), ""]
    if se:
        L += [f"Stack Exchange train (real text, report only): {se['n_tokens']} short tokens, {se['n_cued']} with a cue "
              f"in the window, {se['n_cued_after_prep']} of them right after a preposition, {se['n_v2_flagged']} "
              f"flagged by v2. Words before: " + ", ".join(f"`{k}` {v}" for k, v in se["word_before"].items()), ""]
    (ROOT / "artifacts" / "short_cue_v5_design.md").write_text("\n".join(L))
    print(json.dumps({"selected": _cell(a["selected"]), "left": a["left_after_selected"], "se_train": se}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
