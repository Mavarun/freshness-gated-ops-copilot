"""Numbers in the README's Dec 13 preposition-context section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v5.json").read_text())
DES = json.loads((ROOT / "artifacts" / "short_cue_v5_design.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_v5_posthoc.json").read_text())
HEAD = "## Preposition context on the cued rule (2026-12-13)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def _caught(p, k):
    return sum(r[f"caught_{k}"] for r in p["by_family"].values())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[5].startswith(HEAD)
    assert heads[6].startswith("## Version-shape test on the cued rule (2026-12-10)")
    f, b, r = A["benign_by_frame"]["preposition before"], A["benign"], A["result"]
    assert (f"clears the preposition frame ({f['v2']} -> {f['v5']} of {f['n']} fresh benign sentences) but changes "
            f"{len(b['v5'])} of {b['n']} overall (budget 3) and loses {r['fresh_template_loss']:.4f} of fresh-paste "
            f"recall (allowance 0.05), so `CUED_SHORT_TOKEN_V5` ships off") in heads[5]


def test_design_numbers():
    s, d, se = _section(), DES["selected"], DES["se_train"]
    assert (f"all {DES['n_spent_flags']} of v2's flags on the {DES['n_spent']} spent Dec 7-10 benign sentences") in s
    assert f"{d['flags_removed']} of {DES['n_spent_flags']} spent flags removed, {d['templates_hurt']} of 24" in s
    assert f"of {se['n_cued']} cued short tokens in the Stack Exchange train split, only {se['n_cued_after_prep']}" in s
    assert f"({DES['spent_prep_share']:.4f})" in s


def test_table_and_result():
    s, p1, p3, o, b, r = _section(), A["cued"], A["fresh_templates"], A["outside"], A["benign"], A["result"]
    assert (f"| S1 cued pastes, spent templates (shipped redaction: {_caught(p1, 'shipped')} of {p1['n']:,}) | "
            f"{_caught(p1, 'v5'):,} of {p1['n']:,} ({p1['rate_v5']:.4f}) | >= 0.90 | True |") in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert f"| {len(b['v5'])} of 64 (v2: {len(b['v2'])}) | <= 3 | False |" in s
    n_over = sum(x["n"] for x in A["over_redaction"].values())
    assert f"| S4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    assert (f"| {p3['rate_v2']:.4f} -> {p3['rate_v5']:.4f} (loss {r['fresh_template_loss']:.4f}) | <= 0.05 | False |") in s
    fr = A["benign_by_frame"]
    assert (f"after a preposition, v2 changes {fr['preposition before']['v2']} of 32 and v5 "
            f"{fr['preposition before']['v5']}; in the other frames, {fr['other frame']['v5']} of 32 for both") in s
    assert fr["other frame"]["v2"] == fr["other frame"]["v5"]
    assert f"{len(A['hashes']['v5'])} of 8 cued commit hashes" in s
    assert f"go {len(A['spent']['v2'])} -> {len(A['spent']['v5'])}" in s
    assert not r["ships"]


def test_posthoc_numbers():
    s = _section()
    for w in POST["left_before_counts"]:
        assert f"`{w}`" in s
    assert (f"recall drops to {POST['p1']['rate_adjacent']:.4f} on the spent templates and "
            f"{POST['p3']['rate_adjacent']:.4f} on the fresh ones ({len(POST['p3']['adjacent_lost'])} of 24 lost") in s
    assert f"changes {len(POST['n2']['adjacent'])} of 64 benign sentences" in s
