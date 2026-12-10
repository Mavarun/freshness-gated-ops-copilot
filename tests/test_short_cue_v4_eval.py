"""The committed Dec 10 run matches a re-run of its offline parts, and the call follows the pre-registered bars."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_design as D
from ops_copilot import short_token_protocol as P
from ops_copilot.short_cue_v4_eval import _secrets, decide, offline

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v4.json").read_text())


def test_offline_parts_reproduce():
    got = offline()
    for k in ("cued", "uncued", "benign", "hashes", "dec7_spent", "dec8_spent", "dec9_spent", "over_redaction"):
        assert got[k] == A[k], k


def test_secrets_are_fresh():
    old = set()
    for n, seed in ((C.N_PER_FAMILY, C.TEST_SEED), (V2.N_PER_FAMILY, V2.V2_TEST_SEED),
                    (V3.N_PER_FAMILY, V3.V3_TEST_SEED), (D.DESIGN_PER_FAMILY, D.DESIGN_SEED)):
        old |= {s for _, s in P.short_secrets(P.SHORT_FAMILIES, n, seed)}
    new = {s for _, s in _secrets()}
    assert len(new) == 900 and not old & new


def test_recorded_numbers():
    c = A["cued"]
    assert (c["n"], c["rate_shipped"], c["rate_v2"], c["rate_v3"], c["rate_v4"], c["rate_v4_stems"]) == (
        21600, 0.0, 0.9089, 0.9089, 0.9067, 0.9067)
    assert c["n_secrets_missed"] == 84
    b = A["benign"]
    assert (len(b["v2"]), len(b["v3"]), len(b["v4"]), len(b["v4_stems"])) == (16, 12, 16, 12)
    assert b["v4"] == b["v2"]  # the shape removes none of v2's fresh flags
    assert len(A["hashes"]["v4"]) == 8
    assert A["dec7_spent"]["v4"] == [] and len(A["dec8_spent"]["v4"]) == 2 and len(A["dec9_spent"]["v4"]) == 8
    o = A["outside"]
    assert (o["n_tokens"], o["n_cued"], o["n_flagged"], o["rate"]) == (117, 0, 0, 0.0)  # S2 vacuous again
    assert sum(len(r["changed"]) for r in A["over_redaction"].values()) == 0
    assert sum(r["n"] for r in A["over_redaction"].values()) == 802


def test_call_follows_bars():
    assert decide(A["cued"], A["outside"], A["benign"], A["over_redaction"]) == A["result"]
    assert A["result"] == {"checks": {"S1": True, "S2": True, "S3": False, "S4": True}, "ships": False}
