"""The committed Dec 7 cued short-token run matches a re-run of its offline parts, and the call follows the bars."""

import json
from pathlib import Path

from ops_copilot.short_cue_eval import decide, offline

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "artifacts" / "short_cue.json").read_text())


def test_offline_parts_reproduce():
    got = offline()
    for k in ("cued", "uncued", "benign", "over_redaction"):
        assert got[k] == A[k], k


def test_recorded_numbers():
    assert (A["cued"]["n"], A["cued"]["rate_shipped"], A["cued"]["rate_cued"]) == (3600, 0.0, 1.0)
    assert (A["uncued"]["n"], A["uncued"]["rate_shipped"], A["uncued"]["rate_cued"]) == (1500, 0.2, 0.4)
    assert A["benign"]["changed"] == [
        "the password hashes use argon2id now",
        "rotate the api key after kb5034441 installs",
        "passphrase prompt from yubikey5 hangs",
        "the credential helper in gitlab17 caches nothing",
    ]
    o = A["outside"]
    assert (o["n_tokens"], o["n_cued"], o["n_flagged"], o["rate"]) == (117, 0, 0, 0.0)  # C2 is vacuous
    assert sum(len(r["changed"]) for r in A["over_redaction"].values()) == 0


def test_call_follows_bars():
    assert decide(A["cued"], A["outside"], A["benign"], A["over_redaction"]) == A["result"]
    assert A["result"] == {"checks": {"C1": True, "C2": True, "C3": False, "C4": True}, "ships": False}
