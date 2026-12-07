"""The committed Dec 7 post-hoc reading matches a re-run of its offline parts and selects nothing."""

import json
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_cue_eval import benign
from ops_copilot.short_cue_posthoc import benign_table, grid

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_posthoc.json").read_text())


def test_offline_parts_reproduce():
    assert benign_table() == A["benign"]
    assert grid() == A["grid"]


def test_reading():
    over = {r["token"] for r in A["benign"] if r["score_passes"]}
    assert over == {"argon2id", "aes256gcm", "kb5034441", "yubikey5", "gitlab17", "hmacsha256"}
    # 4 of those 6 sit inside the cue window; aes256gcm and hmacsha256 have their cue 4 tokens back
    changed = {w for s in benign()["changed"] for w in s.split() if w in over}
    assert changed == over - {"aes256gcm", "hmacsha256"}
    assert all(r["dec6_run_floor_drops"] for r in A["benign"])  # real names have <= 3 runs
    cell = {(g["min_runs"], g["threshold"]): (g["cued_recall"], g["benign_over_floor"]) for g in A["grid"]}
    assert cell[(0, 5.0)] == (1.0, 6) and cell[(3, 5.5)] == (0.9333, 0) and cell[(4, 5.0)] == (0.69, 0)
    o = A["outside_cued"]
    assert (o["train"]["n_tokens"], o["train"]["n_cued"], o["train"]["n_flagged"]) == (1012, 10, 1)
    assert (o["test"]["n_tokens"], o["test"]["n_cued"]) == (117, 0)


def test_selects_nothing():
    assert R.CUED_SHORT_TOKEN is False
