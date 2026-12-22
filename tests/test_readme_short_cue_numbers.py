"""Numbers in the README's Dec 7 cued short-token section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_posthoc.json").read_text())
HEAD = "## Short secrets after a credential word (2026-12-07)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[10].startswith(HEAD)
    assert heads[11].startswith("## Short format-free secrets (2026-12-06)")
    p1, b = A["cued"], A["benign"]
    caught = round(p1["rate_cued"] * p1["n"])
    assert (f"catches {caught:,} of {p1['n']:,} cued pastes but changes {len(b['changed'])} of {b['n']} benign "
            f"cued sentences (budget 1), so `CUED_SHORT_TOKEN` ships off") in heads[10]


def test_table():
    s, p1, o = _section(), A["cued"], A["outside"]
    n_over = sum(r["n"] for r in A["over_redaction"].values())
    assert f"(shipped redaction: {round(p1['rate_shipped'] * p1['n'])} of {p1['n']:,})" in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert f"| C3 benign cued sentences changed | {len(A['benign']['changed'])} of 20 | <= 1 | False |" in s
    assert f"| C4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    u = A["uncued"]
    assert f"redacted on {u['rate_cued']:.2f} of {u['n']:,} rows instead of {u['rate_shipped']:.2f}" in s
    for sent in A["benign"]["changed"]:
        assert f"`{next(w for w in sent.split() if any(c.isdigit() for c in w))}`" in s
    assert not A["result"]["ships"]


def test_posthoc_numbers():
    s = _section()
    over = [r for r in POST["benign"] if r["score_passes"]]
    assert f"{len(over)} of the 20 benign identifiers clear the score" in s
    cell = {(g["min_runs"], g["threshold"]): g for g in POST["grid"]}
    assert f"recall cost ({cell[(4, 5.0)]['cued_recall']:.2f} with >= 4 runs)" in s
    assert f"(3 runs and 5.5 bits: {cell[(3, 5.5)]['cued_recall']:.3f})" in s
    o = POST["outside_cued"]
    assert (f"{o['train']['n_cued']} of {o['train']['n_tokens']:,} train and {o['test']['n_cued']} of "
            f"{o['test']['n_tokens']} test Stack Exchange short tokens carry a cue") in s
