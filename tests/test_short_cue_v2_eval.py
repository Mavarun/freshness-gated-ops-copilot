"""The committed Dec 8 run matches a re-run of its offline parts, and the call follows the pre-registered bars."""

import json
from pathlib import Path

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.short_cue_v2_eval import _secrets, decide, offline

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue_v2.json").read_text())


def test_offline_parts_reproduce():
    got = offline()
    for k in ("cued", "uncued", "benign", "hashes", "dec7_spent", "over_redaction"):
        assert got[k] == A[k], k


def test_secrets_are_fresh():
    old = {s for _, s in P.short_secrets(P.SHORT_FAMILIES, C.N_PER_FAMILY, C.TEST_SEED)}
    new = {s for _, s in _secrets()}
    assert len(new) == 300 and not old & new


def test_recorded_numbers():
    c = A["cued"]
    assert (c["n"], c["rate_shipped"], c["rate_v2"], c["n_secrets_missed"]) == (7200, 0.0, 0.9333, 20)
    assert {f: r["caught_v2"] for f, r in c["by_family"].items()} == {
        "short_lower_alnum": 2256, "short_hex": 2304, "short_base62": 2160}
    assert (A["uncued"]["rate_shipped"], A["uncued"]["rate_v2"]) == (0.2, 0.3867)
    assert A["benign"]["changed"] == [
        "credentials on asa5525x firewalls rotate quarterly",
        "secret key via pbkdf2hmac derivation is slow",
        "token signing with secp384r1 keys",
        "secret key on secp521r1 curve",
        "token limits on llama370b are lower",
        "token counts from gpt4turbo are off",
    ]
    assert len(A["hashes"]["changed"]) == len(V.HASH_CUED) == 8  # every cued hash is redacted
    assert A["dec7_spent"]["changed"] == []  # the set the cell was chosen on: clean, as it must be
    o = A["outside"]
    assert (o["n_tokens"], o["n_cued"], o["n_flagged"], o["rate"]) == (117, 0, 0, 0.0)  # V2 is vacuous again
    assert sum(len(r["changed"]) for r in A["over_redaction"].values()) == 0
    assert sum(r["n"] for r in A["over_redaction"].values()) == 802


def test_call_follows_bars():
    assert decide(A["cued"], A["outside"], A["benign"], A["over_redaction"]) == A["result"]
    assert A["result"] == {"checks": {"V1": True, "V2": True, "V3": False, "V4": True}, "ships": False}
