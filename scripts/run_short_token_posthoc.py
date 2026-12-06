"""Post-hoc reading of the Dec 6 short-token run; writes ``artifacts/short_token_posthoc.{json,md}``.

    python scripts/run_short_token_posthoc.py --raw-dir /path/to/se_qa_raw
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_token_posthoc import run  # noqa: E402

ART = ROOT / "artifacts"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    run_art = json.loads((ART / "short_token.json").read_text())
    a = run(ap.parse_args().raw_dir, run_art["outside"]["flagged_distinct"])
    (ART / "short_token_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    L = ["# Short-token post-hoc (selects nothing)", "", "## Why fresh secrets are missed", "",
         "| family | caught | runs < 4 | score < 5.0 | excluded shape |", "| --- | ---: | ---: | ---: | ---: |"]
    for f, r in a["miss_reasons"].items():
        L.append(f"| {f} | {r['caught']} | {r['runs_below_floor']} | {r['score_below_floor']} | {r['excluded_shape']} |")
    L += ["", "## Outside flags by class (test split)", ""]
    L += [f"- {k}: {v}" for k, v in a["flag_classes"].items()]
    L += ["", f"Rule rate: train {a['train_rate']} of {a['n_train_tokens']} tokens, test {a['test_rate']} of "
          f"{a['n_test_tokens']}.", "", "## Sensitivity grid (reported only)", "",
          "| min runs | threshold | fresh recall | SE train rate | SE test rate |", "| ---: | ---: | ---: | ---: | ---: |"]
    for g in a["grid"]:
        L.append(f"| {g['min_runs']} | {g['threshold']} | {g['recall']} | {g['train_rate']} | {g['test_rate']} |")
    (ART / "short_token_posthoc.md").write_text("\n".join(L) + "\n")
    print(json.dumps({k: a[k] for k in ("flag_classes", "train_rate", "test_rate")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
