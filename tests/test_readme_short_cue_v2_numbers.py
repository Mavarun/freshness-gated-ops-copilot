"""Numbers in the README's Dec 8 pre-registered cue section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v2.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_v2_posthoc.json").read_text())
HEAD = "## Pre-registered tighter cue rule on a fresh set (2026-12-08)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[9].startswith(HEAD)
    assert heads[10].startswith("## Short secrets after a credential word (2026-12-07)")
    p1, b = A["cued"], A["benign"]
    caught = round(p1["rate_v2"] * p1["n"])
    assert (f"catches {caught:,} of {p1['n']:,} cued pastes but changes {len(b['changed'])} of {b['n']} fresh benign "
            f"cued sentences (budget 3), so `CUED_SHORT_TOKEN_V2` ships off") in heads[9]


def test_table():
    s, p1, o = _section(), A["cued"], A["outside"]
    n_over = sum(r["n"] for r in A["over_redaction"].values())
    caught = round(p1["rate_v2"] * p1["n"])
    assert (f"| V1 cued pastes redacted (shipped redaction: {round(p1['rate_shipped'] * p1['n'])} of {p1['n']:,}) | "
            f"{caught:,} of {p1['n']:,} ({p1['rate_v2']:.4f}) | >= 0.90 | True |") in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert f"| V3 fresh benign cued sentences changed | {len(A['benign']['changed'])} of 64 | <= 3 | False |" in s
    assert f"| V4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    for sent in A["benign"]["changed"]:
        assert f"`{next(w for w in sent.split() if any(c.isdigit() for c in w))}`" in s
    h, d7, u = A["hashes"], A["dec7_spent"], A["uncued"]
    assert f"all {len(h['changed'])} of {h['n']} cued commit hashes are redacted" in s
    assert f"Dec 7's spent 20 sentences change {len(d7['changed'])}" in s
    assert f"redacted on {u['rate_v2']:.2f} of {u['n']:,} rows instead of {u['rate_shipped']:.2f}" in s
    assert not A["result"]["ships"]


def test_posthoc_numbers():
    s = _section()
    cell = {(g["min_runs"], g["threshold"]): g for g in POST["grid"]}
    assert POST["cells_passing_both"] == [] and "no cell of a 5 x 5 grid" in s
    c0, c3 = cell[(0, 5.5)], cell[(3, 6.0)]
    assert f"Recall {c0['cued_recall']:.3f} comes with {c0['benign_over_floors']} benign" in s
    assert f"{c3['benign_over_floors']} benign comes with recall {c3['cued_recall']:.3f}" in s
    kb = next(r for r in POST["benign"] if r["token"] == "kb5031354")
    assert f"`kb5031354` scores {kb['bits']:.2f} bits but has {kb['runs']} runs" in s
