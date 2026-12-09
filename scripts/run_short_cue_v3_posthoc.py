"""Post-hoc reading of the Dec 9 name-stem run; writes ``artifacts/short_cue_v3_posthoc.{json,md}`` (selects nothing)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_cue_v3_posthoc import run  # noqa: E402


def main() -> int:
    a = run()
    (ROOT / "artifacts" / "short_cue_v3_posthoc.json").write_text(json.dumps(a, indent=2) + "\n")
    g = a["good_turing"]
    L = ["# Dec 9 name-stem rule: post-hoc reading (selects nothing)", "",
         f"Fresh stems the vocabulary knows: {a['stem_known']} of {len(a['rows'])}; of v2's flags, "
         f"{a['v2_flags_stem_known']} have a known stem; {len(a['v2_flags_no_stem'])} have no stem of >= 3 letters at all "
         f"(" + ", ".join(f"`{t}`" for t in a["v2_flags_no_stem"]) + ").", "",
         f"Good-Turing missing mass of Stack Exchange train stems: {g['singleton_stems']} singleton stems / "
         f"{g['stemmed_train_tokens']} stemmed tokens = **{g['missing_mass']:.4f}**", "",
         "| kind | n | stem known | v2 flags | v3 flags |", "| --- | ---: | ---: | ---: | ---: |"]
    L += [f"| {k} | {r['n']} | {r['stem_known']} | {r['v2_flags']} | {r['v3_flags']} |" for k, r in a["by_kind"].items()]
    L += ["", "| token | kind | stem | source | v2 | v3 |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| `{r['token']}` | {r['kind']} | {r['stem'] or '-'} | {r['stem_source'] or '-'} | {r['v2_flag']} | {r['v3_flag']} |"
          for r in a["rows"] if r["v2_flag"] or r["stem_source"]]
    (ROOT / "artifacts" / "short_cue_v3_posthoc.md").write_text("\n".join(L) + "\n")
    print(json.dumps({k: a[k] for k in ("by_kind", "stem_known", "v2_flags_stem_known", "good_turing")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
