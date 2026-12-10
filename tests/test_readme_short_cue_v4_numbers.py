"""Numbers in the README's Dec 10 version-shape section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v4.json").read_text())
DES = json.loads((ROOT / "artifacts" / "short_cue_v4_design.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_v4_posthoc.json").read_text())
HEAD = "## Version-shape test on the cued rule (2026-12-10)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def _caught(p, k):
    return sum(r[f"caught_{k}"] for r in p["by_family"].values())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[0].startswith(HEAD)
    assert heads[1].startswith("## Known-name stems on top of the cued rule (2026-12-09)")
    p1, b = A["cued"], A["benign"]
    assert (f"catches {_caught(p1, 'v4'):,} of {p1['n']:,} cued pastes but changes {len(b['v4'])} of {b['n']} fresh "
            f"benign cued sentences (budget 3), so `CUED_SHORT_TOKEN_V4` ships off") in heads[0]


def test_design_numbers():
    s, d = _section(), DES["selected"]
    assert f"the 148 spent Dec 7-9 benign identifiers ({len(DES['spent_v2_flags'])} flagged by v2)" in s
    assert f"design seed {DES['design_seed']} (3,000 secrets, v2 recall {DES['v2_recall']:.4f})" in s
    assert f"A {DES['n_cells']}-cell grid" in s
    assert (f"It removes {d['flags_removed']} of the 20 spent flags for {d['pos_lost']} design positives "
            f"(recall {d['recall']:.4f})") in s
    assert f"(best {DES['best_no_score']['recall']:.4f})" in s


def test_table_and_result():
    s, p1, o, b = _section(), A["cued"], A["outside"], A["benign"]
    assert (f"| S1 cued pastes redacted (shipped redaction: {_caught(p1, 'shipped')} of {p1['n']:,}) | "
            f"{_caught(p1, 'v4'):,} of {p1['n']:,} ({p1['rate_v4']:.4f}) | >= 0.90 | True |") in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert (f"| S3 fresh benign cued sentences changed | {len(b['v4'])} of 64 (v2: {len(b['v2'])}, Dec 9's v3: "
            f"{len(b['v3'])}) | <= 3 | False |") in s
    n_over = sum(r["n"] for r in A["over_redaction"].values())
    assert f"| S4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    assert b["v4"] == b["v2"] and "removes **none** of v2's 16 fresh flags" in s
    assert f"(it cost {p1['rate_v2'] - p1['rate_v4']:.4f} of recall for nothing)" in s
    assert f"v4 plus Dec 9's stems also changes {len(b['v4_stems'])}" in s
    assert f"{len(A['hashes']['v4'])} of {A['hashes']['n']} cued commit hashes are still redacted" in s
    assert (f"change {len(A['dec7_spent']['v4'])} / {len(A['dec8_spent']['v4'])} / {len(A['dec9_spent']['v4'])}") in s
    assert not A["result"]["ships"]


def test_posthoc_numbers():
    s, r, g = _section(), POST["reasons"], POST["grid"]
    assert (f"{r['suffix >= 3 letters']} have a suffix of 3+ letters" in s and f"{r['1-letter stem']} a 1-letter stem" in s
            and f"{r['stem score >= 4.5']} a stem the character model scores at 4.5+ bits" in s
            and f"{r['2+ trailing digits']} two trailing digits" in s)
    for row in POST["rows"]:
        assert f"`{row['token']}`" in s
    assert f"Re-reading all {g['n_cells']} design cells on the fresh sets, **{g['cells_passing_both']} pass both S1 and S3**" in s
    assert f"still leaves {g['fewest_left_with_recall']['fresh_left']} of {g['n_fresh_flags']}" in s
    assert f"leaving {g['fewest_left_any']['fresh_left']} costs recall {g['fewest_left_any']['fresh_recall']:.4f}" in s
