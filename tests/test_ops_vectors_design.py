"""Design reading for the ops-usage vectors: dev pairs only, fixed selection rules, committed artifact."""

import json
from pathlib import Path

from ops_copilot import ops_vectors as O
from ops_copilot import ops_vectors_design as D
from ops_copilot.synonym_split import load_split

ART = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "ops_vectors_design.json").read_text())


def test_dev_items_never_hold_a_heldout_word():
    split = load_split()
    held = set(split["heldout_words"])
    items = D.dev_items(split)
    assert len(items) == ART["n_dev_items"] == 63
    assert not {it["word"] for it in items} & held
    assert all(it["pair"] in split["dev_pairs"] for it in items)


def _r(hits, gap_hit, gap_miss):
    return {"hits": hits, "hit_cos_median": gap_hit, "miss_cos_median": gap_miss}


def test_choose_cell_rule():
    r = {(5, 0): _r(8, 0.5, 0.4), (1, 1): _r(8, 0.5, 0.3), (2, 0): _r(9, None, 0.3)}
    assert D.choose_cell(r) == (2, 0)  # most hits first
    r[(2, 0)] = _r(8, 0.5, 0.3)
    assert D.choose_cell(r) == (1, 1)  # equal gap -> smaller window


def test_choose_floor_rule():
    reading = {"rows": [{"hit": True, "cos": 0.7}, {"hit": False, "cos": 0.6}, {"hit": False, "cos": 0.4},
                        {"hit": False, "cos": None}]}
    assert D.choose_floor(reading) == 0.45
    assert D.choose_floor({"rows": [{"hit": False, "cos": 0.9}]}) is None


def test_artifact_choice_and_committed_table_reproduce_it():
    assert ART["chosen"] == {"window": O.WINDOW, "rank": O.RANK} and ART["floor"] == 0.65
    cell = next(c for c in ART["cells"] if c["window"] == 1 and c["rank"] == "cos_cooc")
    assert max(c["hits"] for c in ART["cells"]) == cell["hits"] == 8
    t = O.load_table()
    r = D.read(lambda w: [(x[0], x[1]) for x in t.get(w)], D.dev_items())
    assert (r["hits"], r["covered"], r["in_top3"]) == (cell["hits"], cell["covered"], cell["in_top3"])
    assert [x["top1"] for x in r["rows"]] == [x["top1"] for x in ART["chosen_rows"]]
    assert D.floor_curve(r) == ART["floor_curve"]
