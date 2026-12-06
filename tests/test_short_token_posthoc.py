"""Dec 6 short-token post-hoc: offline part re-runs, recorded readings hold, and it selected nothing."""

import json
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_token_posthoc import flag_class, miss_reasons

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_token_posthoc.json").read_text())
RUN = json.loads((ROOT / "artifacts" / "short_token.json").read_text())


def test_miss_reasons_reproduce_and_runs_floor_drops_every_miss():
    assert miss_reasons() == A["miss_reasons"]
    for fam, r in A["miss_reasons"].items():
        assert r["score_below_floor"] == 0, fam
        assert r["caught"] == RUN["recall"]["families"][fam]["caught"]


def test_flag_classes_cover_the_run():
    assert sum(A["flag_classes"].values()) == RUN["outside"]["n_flagged"] == 13
    assert A["flag_classes"]["named standard / OS release"] == 4
    assert all(flag_class(t) == c for t, c in A["flag_class_of"].items())


def test_train_test_gap_and_no_cell_passes_both_bars():
    assert (A["train_rate"], A["test_rate"]) == (0.0455, 0.1111)
    assert not [g for g in A["grid"] if g["recall"] >= 0.60 and g["test_rate"] <= 0.05]


def test_selected_nothing():
    assert R.RANDOM_TOKEN_SHORT is False
