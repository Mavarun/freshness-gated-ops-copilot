"""The Dec 10 post-hoc reading reproduces from the committed artifact and selects nothing."""

import json
from pathlib import Path

from ops_copilot import explain_redact as R
from ops_copilot.short_cue_v4_posthoc import reason, run

A = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "short_cue_v4_posthoc.json").read_text())


def test_reproduces():
    assert json.loads(json.dumps(run())) == A


def test_reasons():
    assert reason("isr4331k9") == "excluded"
    assert reason("ruby33dev") == "suffix >= 3 letters" and reason("c9300l48") == "1-letter stem"
    assert reason("dl360g11") == "2+ trailing digits" and reason("epyc9654p") == "stem score >= 4.5"
    assert A["reasons"] == {"suffix >= 3 letters": 6, "1-letter stem": 4, "stem score >= 4.5": 4, "2+ trailing digits": 2}
    assert len(A["rows"]) == 16 and all(r["reason"] != "excluded" for r in A["rows"])


def test_no_grid_cell_passes_on_fresh_data_and_nothing_flips():
    g = A["grid"]
    assert (g["n_cells"], g["n_fresh_flags"], g["cells_passing_both"]) == (288, 16, 0)
    assert (g["fewest_left_with_recall"]["fresh_left"], g["fewest_left_with_recall"]["fresh_recall"]) == (11, 0.9011)
    assert (g["fewest_left_any"]["fresh_left"], g["fewest_left_any"]["fresh_recall"]) == (3, 0.7844)
    assert R.CUED_SHORT_TOKEN_V4 is False
