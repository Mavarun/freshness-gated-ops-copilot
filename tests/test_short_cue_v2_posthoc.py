"""The committed Dec 8 post-hoc reading matches a re-run and selects nothing."""

import json
from collections import Counter
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_cue_v2_eval import changed
from ops_copilot import short_cue_v2_protocol as V
from ops_copilot.short_cue_v2_posthoc import run

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v2_posthoc.json").read_text())


def test_reproduces():
    assert run() == A


def test_kinds_cover_the_set():
    assert Counter(r["kind"] for r in A["benign"]) == {
        "os / server / runtime": 41, "algorithm / curve": 10, "ticket / KB id": 8, "ML model": 5}
    assert [r["token"] for r in A["benign"]] == [next(w for w in s.split() if any(c.isdigit() for c in w)
                                                      and any(c.isalpha() for c in w) and 8 <= len(w) <= 11)
                                                 for s in V.BENIGN_CUED_V2]


def test_reading():
    over = {r["token"] for r in A["benign"] if r["over_floors"]}
    assert over == {"asa5525x", "pbkdf2hmac", "secp384r1", "secp521r1", "llama370b", "gpt4turbo"}
    # token level equals sentence level: every one of them changed its sentence in the run
    assert {w for s in changed(V.BENIGN_CUED_V2)["changed"] for w in s.split()} >= over
    # the run floor dropped every ticket / KB id, though kb5031354 scores 6.46 bits
    assert not any(r["over_floors"] for r in A["benign"] if r["kind"] == "ticket / KB id")
    cell = {(g["min_runs"], g["threshold"]): (g["cued_recall"], g["benign_over_floors"]) for g in A["grid"]}
    assert cell[(3, 5.5)] == (0.9333, 6) and cell[(3, 6.0)] == (0.8, 1) and cell[(4, 5.0)] == (0.7067, 3)
    assert cell[(0, 5.5)] == (0.97, 12)
    assert A["cells_passing_both"] == []  # no cue + runs + score cell reaches 0.90 with <= 3 of 64


def test_selects_nothing():
    assert R.CUED_SHORT_TOKEN_V2 is False and R.CUED_SHORT_TOKEN is False
