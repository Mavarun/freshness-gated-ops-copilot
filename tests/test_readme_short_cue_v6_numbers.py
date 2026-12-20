"""Numbers in the README's Dec 14 right-context section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v6.json").read_text())
DES = json.loads((ROOT / "artifacts" / "short_cue_v6_design.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_cue_series_posthoc.json").read_text())
HEAD = "## Right context on the cued rule (2026-12-14)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return " ".join(TEXT[start: TEXT.index("\n## ", start + 5)].split())


def _caught(p, k):
    return sum(r[f"caught_{k}"] for r in p["by_family"].values())


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[3].startswith(HEAD)
    assert heads[4].startswith("## Preposition context on the cued rule (2026-12-13)")
    f, b, r = A["benign_by_frame"]["plural after"], A["benign"], A["result"]
    assert (f"clears the plural-head frame ({f['v2']} -> {f['v6']} of {f['n']} fresh benign sentences) but changes "
            f"{len(b['v6'])} of {b['n']} overall (budget 3) and loses {r['fresh_template_loss']:.4f} of fresh-paste "
            f"recall (allowance 0.05), so `CUED_SHORT_TOKEN_V6` ships off and the cued short-secret series stops") in heads[3]


def test_design_numbers():
    s, d, se = _section(), DES["selected"], DES["se_train"]
    assert f"On the {DES['n_spent']} spent sentences, {DES['flag_plural_after']} of Dec 8's {DES['n_spent_flags']}" in s
    assert (f"{d['flags_removed']} of {DES['n_spent_flags']} spent flags removed, {d['templates_hurt']} of "
            f"{DES['n_templates']} spent paste templates suppressed") in s
    assert f"{se['n_cued_head_noun']} of {se['n_cued']} cued short tokens in the Stack Exchange train split" in s
    assert (d["list"], d["min_len"]) == ("wide", 4) and "picks wide at 4 letters" in s


def test_table_and_result():
    s, p1, p3, o, b, r = _section(), A["cued"], A["fresh_templates"], A["outside"], A["benign"], A["result"]
    assert (f"| S1 cued pastes, Dec 7-8 templates (shipped redaction: {_caught(p1, 'shipped')} of {p1['n']:,}) | "
            f"{_caught(p1, 'v6'):,} of {p1['n']:,} ({p1['rate_v6']:.4f}) | >= 0.90 | True |") in s
    assert f"| {o['n_flagged']} of {o['n_tokens']} (none has a cue) | <= 0.05 | True |" in s and o["n_cued"] == 0
    assert f"| {len(b['v6'])} of 64 (v2: {len(b['v2'])}) | <= 3 | False |" in s
    n_over = sum(x["n"] for x in A["over_redaction"].values())
    assert f"| S4 queries / repo-text lines changed | 0 of {n_over} | 0 | True |" in s
    assert (f"| {p3['rate_v2']:.4f} -> {p3['rate_v6']:.4f} (loss {r['fresh_template_loss']:.4f}) | <= 0.05 | False |") in s
    fr = A["benign_by_frame"]
    assert (f"v2 changes {fr['plural after']['v2']} of 32 and v6 {fr['plural after']['v6']}") in s
    assert f"in the other frame, {fr['other after']['v6']} of 32 for both" in s
    assert fr["other after"]["v2"] == fr["other after"]["v6"]
    lost = [t for t, x in p3["by_template"].items() if x["v6"] < x["v2"]]
    assert f"{len(lost)} of the 8 plural-shaped templates lose every secret" in s
    assert all(p3["by_template"][t]["v6"] == 0 for t in lost)
    assert f"{len(A['hashes']['v6'])} of 8 cued commit hashes" in s
    assert f"go {len(A['spent']['v2'])} -> {len(A['spent']['v6'])}" in s
    assert not r["ships"]


def test_posthoc_numbers():
    s = _section()
    for row in POST["series"]:
        assert f"| {row['date']} |" in s and f"| {row['changed']} of {row['n']} | {row['budget']} |" in s
    for k, label in (("dec14", "Dec 14"), ("dec13", "Dec 13")):
        x = POST["both_contexts"][k]
        loss = round(x["recall"]["v2"] - x["recall"]["both"], 4)
        assert f"on the {label} sets they change {x['benign_changed']['both']} of 64" in s
        assert f"{loss:.4f}" in s
    bs = POST["blind_spot"]
    assert f"Of {bs['n_v2_flags']} v2 flags on the {bs['n_sentences']} spent benign sentences, {bs['n_left_by_both']}" in s


def test_series_stop_is_recorded():
    s = _section()
    assert "The series stops here" in s and "stay out of scope" in s
    assert "Dec 14 ran that test; it failed, and the series stopped" in " ".join(TEXT.split())
