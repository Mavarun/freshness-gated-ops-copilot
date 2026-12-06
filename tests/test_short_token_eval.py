"""The committed Dec 6 short-token run matches a re-run of its offline parts, and the call follows the bars."""

import json
from pathlib import Path

from ops_copilot import short_token_protocol as P
from ops_copilot.short_token_eval import decide, over_redaction, recall, repo_text

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_token.json").read_text())


def test_offline_parts_reproduce():
    assert recall() == A["recall"]
    assert repo_text() == A["repo_text"]
    assert over_redaction() == A["over_redaction"]


def test_recorded_numbers():
    fam = {k: (v["caught"], v["n"]) for k, v in A["recall"]["families"].items()}
    assert fam == {"short_lower_alnum": (216, 300), "short_hex": (240, 300), "short_base62": (128, 300),
                   "short_symbols": (33, 300)}
    assert A["recall"]["pooled"] == 0.6489
    assert (A["outside"]["n_flagged"], A["outside"]["n_tokens"], A["outside"]["rate"]) == (13, 117, 0.1111)
    assert sum(r["n_shape"] for r in A["repo_text"].values()) == 0  # S2 is vacuous: no letter+digit short token


def test_call_follows_bars():
    r = decide(A["recall"], A["repo_text"], A["outside"], A["over_redaction"])
    assert r == A["result"]
    assert r["checks"] == {"S1": True, "S2": True, "S3": False, "S4": True} and r["ships"] is False
    assert A["outside"]["rate"] > P.MAX_OUTSIDE_FPR


def test_pipeline_reading_reproduces():
    from ops_copilot.short_token_eval import pipeline_probe

    p = json.loads((ROOT / "artifacts" / "short_token_pipeline.json").read_text())
    assert pipeline_probe() == p
    assert p["rows"] == 45 and p["fields_leak_short"] < p["fields_leak_shipped"]
    # every row the knob still leaks holds a secret the rule does not detect
    assert p["fields_leak_short"] <= p["rows"] - p["detected"]
