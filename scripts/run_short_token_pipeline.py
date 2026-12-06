"""Pipeline-level reading of the Dec 6 short-token rule (reported, no call); writes artifacts/short_token_pipeline.json.

    python scripts/run_short_token_pipeline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.short_token_eval import pipeline_probe  # noqa: E402


def main() -> int:
    a = pipeline_probe()
    (ROOT / "artifacts" / "short_token_pipeline.json").write_text(json.dumps(a, indent=2) + "\n")
    print(json.dumps(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
