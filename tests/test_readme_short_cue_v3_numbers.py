"""Numbers in the README's Dec 9 name-stem section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v3.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_v3_posthoc.json").read_text())
STEMS = json.loads((ROOT / "artifacts" / "name_stems.json").read_text())
HEAD = "## Known-name stems on top of the cued rule (2026-12-09)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def _caught(p, k):
    return sum(r[f"caught_{k}"] for r in p["by_family"].values())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[1].startswith(HEAD)
    assert heads[2].startswith("## Pre-registered tighter cue rule on a fresh set (2026-12-08)")
    p1, b = A["cued"], A["benign"]
    assert (f"catches {_caught(p1, 'v3'):,} of {p1['n']:,} cued pastes but changes {len(b['v3'])} of {b['n']} fresh "
            f"benign cued sentences (budget 3), so `CUED_SHORT_TOKEN_V3` ships off") in heads[1]


def test_table_and_result():
    s, p1, o, b = _section(), A["cued"], A["outside"], A["benign"]
    assert (f"| S1 cued pastes redacted (shipped redaction: {_caught(p1, 'shipped')} of {p1['n']:,}) | "
            f"{_caught(p1, 'v3'):,} of {p1['n']:,} ({p1['rate_v3']:.4f}) | >= 0.90 | True |") in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert f"| S3 fresh benign cued sentences changed | {len(b['v3'])} of 64 (v2: {len(b['v2'])}) | <= 3 | False |" in s
    n_over = sum(r["n"] for r in A["over_redaction"].values())
    assert f"| S4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    for sent in b["v3"]:
        assert f"`{next(w for w in sent.split() if any(c.isdigit() for c in w))}`" in s
    assert f"removes 0 of v2's {len(b['v2'])}" in s and not b["v3_train_only"] != b["v2"]
    assert f"{len(A['hashes']['v3'])} of {A['hashes']['n']} cued commit hashes are still redacted" in s
    assert f"v2 on the same seed also {p1['rate_v2']:.4f}" in s
    assert not A["result"]["ships"]


def test_vocabulary_and_posthoc_numbers():
    s, g = _section(), POST["good_turing"]
    assert (f"{len(STEMS['stems'])} stems, {len(STEMS['train_stems'])} from {STEMS['train_tokens']} train tokens and "
            f"{len(STEMS['spent_stems'])} from the spent sets") in s
    assert f"knows {POST['stem_known']} of 64 fresh stems" in s
    assert (f"missing mass of the train stems is {g['missing_mass']:.3f} ({g['singleton_stems']} singleton stems / "
            f"{g['stemmed_train_tokens']} stemmed tokens)") in s
    hw = POST["by_kind"]["network / hardware"]
    assert f"({hw['v2_flags']} of {hw['n']} flagged, {hw['stem_known']} of {hw['n']} stems known)" in s
