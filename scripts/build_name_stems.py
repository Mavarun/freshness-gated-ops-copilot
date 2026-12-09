"""Build ``artifacts/name_stems.json`` by the Dec 9 frozen recipe (``short_cue_v3_protocol``).

    python scripts/build_name_stems.py --raw-dir /path/to/se_qa_raw

Reads only the Stack Exchange train split and the spent Dec 7 / Dec 8 benign sets.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.name_stems import ARTIFACT, build  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=Path, required=True)
    a = build(ap.parse_args().raw_dir)
    ARTIFACT.write_text(json.dumps(a, indent=1) + "\n")
    print(json.dumps({"train_tokens": a["train_tokens"], "train_stems": len(a["train_stems"]),
                      "spent_stems": len(a["spent_stems"]), "stems": len(a["stems"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
