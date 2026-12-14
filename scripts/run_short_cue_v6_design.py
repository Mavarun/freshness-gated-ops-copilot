"""Design reading on spent data for the Dec 14 right-context rule; writes ``artifacts/short_cue_v6_design.{json,md}``.

    python scripts/run_short_cue_v6_design.py [--raw-dir /path/to/se_qa_raw]

Without ``--raw-dir`` the report-only Stack Exchange train reading is kept from the committed artifact.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v6_design import run, se_train  # noqa: E402

OUT = ROOT / "artifacts" / "short_cue_v6_design.json"


def _cell(r: dict) -> str:
    return (f"argument list `{r['list']}`, plural >= {r['min_len']} letters: removes {r['flags_removed']} spent "
            f"flags, suppresses {r['templates_hurt']} of the spent paste templates")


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
    L = ["# Right-context signal: design reading on spent data (Dec 14)", "",
         f"Spent benign sentences: {a['n_spent']}; Dec 8's v2 flags {a['n_spent_flags']}, of which "
         f"{a['flag_plural_after']} are followed by a plural-shaped word.", "",
         "Word right after the flagged token: " + ", ".join(f"`{k}` {v}" for k, v in a["flag_word_after"].items()), "",
         f"Word right after the secret in the {a['n_templates']} spent paste templates (`$` = end of text): "
         + ", ".join(f"`{w}`" for w in a["template_word_after"]), "",
         "| argument list | min plural length | spent flags removed | templates suppressed |",
         "| --- | ---: | ---: | ---: |"]
    L += [f"| {r['list']} | {r['min_len']} | {r['flags_removed']} of {a['n_spent_flags']} | {r['templates_hurt']} |"
          for r in a["grid"]]
    L += ["", f"**Selected:** {_cell(a['selected'])}.", "",
          "Left flagged: " + ", ".join(f"`{t}`" for t in a["left_after_selected"]), ""]
    if se:
        L += [f"Stack Exchange train (real text, report only): {se['n_tokens']} short tokens, {se['n_cued']} with a cue "
              f"in the window, {se['n_cued_head_noun']} of them before a plural head noun. Words after: "
              + ", ".join(f"`{k}` {v}" for k, v in se["word_after"].items()), ""]
    (ROOT / "artifacts" / "short_cue_v6_design.md").write_text("\n".join(L))
    print(json.dumps({"selected": _cell(a["selected"]), "left": a["left_after_selected"], "se_train": se}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
