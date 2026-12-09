"""The committed Dec 9 post-hoc reading matches a re-run and selects nothing."""

import json
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_cue_v3_posthoc import run

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v3_posthoc.json").read_text())
RUN = json.loads((ROOT / "artifacts" / "short_cue_v3.json").read_text())


def test_reproduces():
    assert run() == A


def test_token_level_matches_the_run():
    # every fresh sentence has its cue in the window, so token flags equal sentence changes
    assert sum(r["v2_flag"] for r in A["rows"]) == len(RUN["benign"]["v2"]) == 14
    assert sum(r["v3_flag"] for r in A["rows"]) == len(RUN["benign"]["v3"]) == 10


def test_reading():
    assert A["stem_known"] == 22 and A["v2_flags_stem_known"] == 4
    assert A["v2_flags_no_stem"] == ["a100sxm4", "ed25519sk"]
    hw = A["by_kind"]["network / hardware"]
    assert (hw["n"], hw["stem_known"], hw["v2_flags"], hw["v3_flags"]) == (10, 1, 6, 6)
    # every flag the stems removed came from the spent sets, none from Stack Exchange train
    removed = [r for r in A["rows"] if r["v2_flag"] and not r["v3_flag"]]
    assert {r["stem_source"] for r in removed} == {"spent"} and len(removed) == 4
    g = A["good_turing"]
    assert (g["stemmed_train_tokens"], g["singleton_stems"], g["missing_mass"]) == (715, 148, 0.207)


def test_selects_nothing():
    assert R.CUED_SHORT_TOKEN_V3 is False and R.CUED_SHORT_TOKEN_V2 is False
