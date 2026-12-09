"""The committed Dec 9 run matches a re-run of its offline parts, and the call follows the pre-registered bars."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_token_protocol as P
from ops_copilot.short_cue_v3_eval import _secrets, decide, offline

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v3.json").read_text())


def test_offline_parts_reproduce():
    got = offline()
    for k in ("cued", "uncued", "benign", "hashes", "dec7_spent", "dec8_spent", "over_redaction"):
        assert got[k] == A[k], k


def test_secrets_are_fresh():
    old = {s for _, s in P.short_secrets(P.SHORT_FAMILIES, C.N_PER_FAMILY, C.TEST_SEED)}
    old |= {s for _, s in P.short_secrets(P.SHORT_FAMILIES, V2.N_PER_FAMILY, V2.V2_TEST_SEED)}
    new = {s for _, s in _secrets()}
    assert len(new) == 300 and not old & new


def test_recorded_numbers():
    c = A["cued"]
    assert (c["n"], c["rate_shipped"], c["rate_v2"], c["rate_v3"], c["rate_v3_train_only"]) == (7200, 0.0, 0.9133, 0.9133, 0.9133)
    assert c["n_secrets_missed"] == 26
    b = A["benign"]
    assert (len(b["v2"]), len(b["v3"]), len(b["v3_train_only"])) == (14, 10, 14)
    assert set(b["v2"]) - set(b["v3"]) == {"secret wrapping with aes128gcm is default",
                                          "password hashing with pbkdf2sha1 is legacy",
                                          "token count on qwen2vl7b is high", "token budget for llama318b jobs"}
    assert len(A["hashes"]["v3"]) == 8  # every cued hash is still redacted
    assert A["dec7_spent"]["v3"] == [] and A["dec8_spent"]["v3"] == []  # trained on: clean, as they must be
    assert len(A["dec8_spent"]["v2"]) == 6 and len(A["dec8_spent"]["v3_train_only"]) == 4
    o = A["outside"]
    assert (o["n_tokens"], o["n_cued"], o["n_flagged"], o["rate"]) == (117, 0, 0, 0.0)  # S2 vacuous again
    assert sum(len(r["changed"]) for r in A["over_redaction"].values()) == 0
    assert sum(r["n"] for r in A["over_redaction"].values()) == 802


def test_call_follows_bars():
    assert decide(A["cued"], A["outside"], A["benign"], A["over_redaction"]) == A["result"]
    assert A["result"] == {"checks": {"S1": True, "S2": True, "S3": False, "S4": True}, "ships": False}
