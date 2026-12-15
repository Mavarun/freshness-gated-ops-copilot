"""The frozen ops-vector protocol: arms, floors from the design artifact, bars as on Nov 23."""

import dataclasses
import json
from pathlib import Path

from ops_copilot import dupe_paraphrase_protocol as nov23
from ops_copilot import ops_vectors_protocol as P
from ops_copilot.config import CopilotConfig

ROOT = Path(__file__).resolve().parents[1]
DESIGN = json.loads((ROOT / "artifacts" / "ops_vectors_design.json").read_text())


def test_floors_come_from_the_committed_design_curve():
    assert P.DESIGN_FLOOR == DESIGN["floor"] == CopilotConfig().ops_vectors_min_cos
    curve = {r["floor"]: r for r in DESIGN["floor_curve"]}
    assert curve[P.WIDE_FLOOR]["hits"] == 6 and curve[P.WIDE_FLOOR]["misses"] == 14
    assert max(f for f, r in curve.items() if r["hits"] >= 6) == P.WIDE_FLOOR


def test_arms_are_valid_configs_and_knob_off_in_shipped():
    assert list(P.ARMS) == ["shipped", "design_known", "design_lone", "design_all", "wide_lone", "wide_all"]
    assert CopilotConfig().use_ops_vectors is False and P.ARMS["shipped"] == {}
    for name, arm in P.ARMS.items():
        cfg = dataclasses.replace(CopilotConfig(), **arm)
        if name != "shipped":
            assert cfg.use_ops_vectors and cfg.ops_vectors_scope in ("known", "lone", "all")
    assert set(P.READOUT_ARMS) <= set(P.ARMS)


def test_bars_and_sets_match_nov23():
    assert (P.MIN_GAIN_CAL, P.MIN_GAIN_CONFIRM, P.MAX_SWAP_RISE) == (2, 2, 0.01)
    assert P.CAL_FILES == nov23.CAL_FILES and P.CONFIRM_FILES == nov23.CONFIRM_FILES
    assert P.CONFIRM_SEED == 1215 != nov23.CONFIRM_SEED and P.DEV10_FILE in P.CONFIRM_FILES


def _score(answered, rate, opened=5):
    return {"answered": answered, "refuse_opened": opened, "rates": {"null_pass_rate": rate}}


def test_pick_rule():
    s = {"shipped": _score(50, 0.03), "design_known": _score(52, 0.035), "design_lone": _score(53, 0.035),
         "design_all": _score(53, 0.05), "wide_lone": _score(53, 0.035), "wide_all": _score(60, 0.2)}
    assert P.pick(s, {}) == "design_lone"  # largest eligible gain, lower swap rate, earlier arm
    assert P.pick(s, {"design_lone": 1}) == "wide_lone"
    assert P.pick({"shipped": _score(50, 0.03), "wide_all": _score(51, 0.03)}, {}) is None


def test_heldout_items_are_heldout_only():
    from ops_copilot.ops_vectors_design import dev_items
    from ops_copilot.synonym_split import load_split

    split = load_split()
    items = P.heldout_items(split)
    assert items and all(it["pair"] in split["heldout_pairs"] for it in items)
    assert not {it["word"] for it in items} & {it["word"] for it in dev_items(split)}
