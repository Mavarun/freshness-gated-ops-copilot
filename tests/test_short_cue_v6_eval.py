"""The committed Dec 14 run matches a re-run of its offline parts, and the call follows the pre-registered bars."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_design as D4
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_cue_v5_protocol as V5
from ops_copilot import short_token_protocol as P
from ops_copilot.short_cue_v6_eval import _secrets, decide, offline

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v6.json").read_text())


def test_offline_parts_reproduce():
    got = json.loads(json.dumps(offline()))
    for k in ("cued", "fresh_templates", "fresh_by_group", "uncued", "benign", "benign_by_frame", "hashes", "spent",
              "over_redaction"):
        assert got[k] == A[k], k


def test_secrets_are_fresh():
    old = set()
    for n, seed in ((C.N_PER_FAMILY, C.TEST_SEED), (V2.N_PER_FAMILY, V2.V2_TEST_SEED),
                    (V3.N_PER_FAMILY, V3.V3_TEST_SEED), (V4.N_PER_FAMILY, V4.V4_TEST_SEED),
                    (V5.N_PER_FAMILY, V5.V5_TEST_SEED), (D4.DESIGN_PER_FAMILY, D4.DESIGN_SEED)):
        old |= {s for _, s in P.short_secrets(P.SHORT_FAMILIES, n, seed)}
    new = {s for _, s in _secrets()}
    assert len(new) == 900 and not old & new


def test_recorded_numbers():
    c, f = A["cued"], A["fresh_templates"]
    assert (c["n"], c["rate_shipped"], c["rate_v2"], c["rate_v6"]) == (21600, 0.0, 0.9, 0.9)
    assert (f["n"], f["rate_shipped"], f["rate_v2"], f["rate_v6"]) == (21600, 0.125, 0.875, 0.725)
    lost = [t for t, r in f["by_template"].items() if r["v6"] < r["v2"]]
    assert lost == ["my gitlab token {s} expires tonight", "the api key {s} grants admin", "otp {s} shows as invalid",
                    "the root password {s} seems wrong"]
    assert A["fresh_by_group"]["plural-shaped after"] == {"n_templates": 8, "v2": 6480, "v6": 3240}
    assert (len(A["benign"]["v2"]), len(A["benign"]["v6"])) == (18, 10)
    assert A["benign_by_frame"] == {"plural after": {"n": 32, "v2": 9, "v6": 1},
                                    "other after": {"n": 32, "v2": 9, "v6": 9}}
    assert len(A["hashes"]["v6"]) == 8 and len(A["spent"]["v2"]) == 47 and len(A["spent"]["v6"]) == 19
    o = A["outside"]
    assert (o["n_tokens"], o["n_cued"], o["n_flagged"], o["rate"]) == (117, 0, 0, 0.0)  # S2 vacuous again
    assert sum(len(r["changed"]) for r in A["over_redaction"].values()) == 0
    assert sum(r["n"] for r in A["over_redaction"].values()) == 802


def test_call_follows_bars():
    assert decide(A["cued"], A["fresh_templates"], A["outside"], A["benign"], A["over_redaction"]) == A["result"]
    assert A["result"] == {"checks": {"S1": True, "S2": True, "S3": False, "S4": True, "S5": False},
                           "fresh_template_loss": 0.15, "ships": False}
