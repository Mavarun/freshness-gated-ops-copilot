"""Numbers in the README's Dec 6 short-token section match the committed artifacts."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_token.json").read_text())
POST = json.loads((ROOT / "artifacts" / "short_token_posthoc.json").read_text())
HEAD = "## Short format-free secrets (2026-12-06)"
TEXT = (ROOT / "README.md").read_text(encoding="utf-8")


def _section() -> str:
    start = TEXT.index(HEAD)
    return TEXT[start: TEXT.index("\n## ", start + 5)]


def test_newest_first_and_head():
    heads = [h for h in TEXT.splitlines() if h.startswith("## ")]
    assert heads[11].startswith(HEAD)
    assert heads[12].startswith("## Stem-aware key-term grounding (2026-12-04)")
    o = A["outside"]
    assert (f"catches {A['recall']['pooled']:.3f} of fresh short secrets but flags {o['n_flagged']} of "
            f"{o['n_tokens']} outside short tokens (budget 5%), so `RANDOM_TOKEN_SHORT` ships off") in heads[11]


def test_table():
    s, f = _section(), A["recall"]["families"]
    assert (f"lower_alnum {f['short_lower_alnum']['caught']}, hex {f['short_hex']['caught']}, base62 "
            f"{f['short_base62']['caught']} of 300 each) | {A['recall']['pooled']:.3f} | >= 0.60 | True |") in s
    assert f"| {A['outside']['n_flagged']} of {A['outside']['n_tokens']} ({A['outside']['rate']:.3f}) | <= 0.05 | False |" in s
    n_q = sum(r["n"] for r in A["over_redaction"].values())
    assert f"| S4 queries redacted differently | 0 of {n_q} | 0 | True |" in s
    assert f"caught {f['short_symbols']['caught']} of 300 times" in s
    assert not A["result"]["ships"]


def test_posthoc_numbers():
    s = " ".join(_section().split())
    c = POST["flag_classes"]
    assert (f"{c['other (random-looking)']} random-looking example ids, {c['named standard / OS release']} named "
            f"standards or OS releases") in s
    assert f"{c['duration']} durations and {c['hex-only (hash / id fragment)']} hex fragment" in s
    assert f"so {POST['miss_reasons']['short_base62']['runs_below_floor']} of 300 have" in s
    assert (f"{POST['train_rate']:.3f} on the {POST['n_train_tokens']:,}-token train split and "
            f"{POST['test_rate']:.3f} on the {POST['n_test_tokens']}-token test split") in s


def test_pipeline_numbers():
    p = json.loads((ROOT / "artifacts" / "short_token_pipeline.json").read_text())
    s = " ".join(_section().split())
    assert f"fields on {p['fields_leak_shipped']} of {p['rows']} rows, and in the explanation on {p['explanation_leak_shipped']}" in s
    assert f"field leaks fall to {p['fields_leak_short']} of {p['rows']}" in s
    assert f"(it detects {p['detected']} of {p['rows']})" in s
