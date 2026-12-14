"""Post-hoc on the Dec 14 run and the cued short-secret series close-out; writes ``artifacts/short_cue_series_posthoc.{json,md}``.

    python scripts/run_short_cue_series_posthoc.py

Selects nothing: every set it reads is spent.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_series_posthoc import run  # noqa: E402


def main() -> int:
    a = run()
    (ROOT / "artifacts" / "short_cue_series_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    L = ["# Cued short secrets: Dec 14 post-hoc and series close-out (selects nothing)", "",
         "| fresh set | rule | changed | budget | fresh-template loss | ships |",
         "| --- | --- | ---: | ---: | ---: | --- |"]
    for r in a["series"]:
        loss = "-" if r["fresh_template_loss"] is None else f"{r['fresh_template_loss']:.4f}"
        L.append(f"| {r['date']} | {r['rule']} | {r['changed']} of {r['n']} | {r['budget']} | {loss} | {r['ships']} |")
    L += ["", "Both contexts at once (a v2 hit vetoed by either rule; 90 seed-14141 secrets per template):", "",
          "| set | benign changed v2 / v5 / v6 / both | paste recall v2 / v5 / v6 / both |",
          "| --- | --- | --- |"]
    for k, r in a["both_contexts"].items():
        b, c = r["benign_changed"], r["recall"]
        L.append(f"| {k} | {b['v2']} / {b['v5']} / {b['v6']} / {b['both']} of {r['n_benign']} | "
                 f"{c['v2']:.4f} / {c['v5']:.4f} / {c['v6']:.4f} / {c['both']:.4f} |")
    bs = a["blind_spot"]
    L += ["", f"Blind spot: of {bs['n_v2_flags']} v2 flags on the {bs['n_sentences']} spent benign sentences, "
          f"{bs['n_left_by_both']} survive both context rules:", ""] + [f"- `{s}`" for s in bs["left"]]
    L += ["", "Word before: " + ", ".join(f"`{k}` {v}" for k, v in bs["word_before"].items()),
          "Word after: " + ", ".join(f"`{k}` {v}" for k, v in bs["word_after"].items()), ""]
    (ROOT / "artifacts" / "short_cue_series_posthoc.md").write_text("\n".join(L))
    print(json.dumps({"both": a["both_contexts"], "blind_spot": bs["n_left_by_both"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
