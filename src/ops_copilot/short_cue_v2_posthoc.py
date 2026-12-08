"""Post-hoc reading of the Dec 8 run (selects nothing; ``CUED_SHORT_TOKEN_V2`` stays off; the 64 sentences are now spent).

1. Each fresh benign identifier's score and letter / digit runs, by kind, and which cleared both floors.
2. A frontier over (run floor, threshold) on the fresh set and the seed 8080 secrets: does *any*
   cue + runs + score cell reach recall >= 0.90 with <= 3 of 64 benign identifiers over the floors?
   Every benign sentence holds its cue inside the window, so token level equals sentence level here.
   If no cell does, a sharper character score cannot fix the cued rule and the next step needs another
   signal.
"""

from __future__ import annotations

from typing import Any

from ops_copilot import short_cue_v2_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import default_model

GRID_RUNS = (0, 2, 3, 4, 5)
GRID_THRESHOLDS = (5.0, 5.5, 6.0, 6.5, 7.0)
KINDS = ((0, 41, "os / server / runtime"), (41, 51, "algorithm / curve"), (51, 59, "ticket / KB id"),
         (59, 64, "ML model"))


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def benign_table() -> list[dict[str, Any]]:
    m = default_model()
    rows = []
    for lo, hi, kind in KINDS:
        for s in V.BENIGN_CUED_V2[lo:hi]:
            t = _ident(s)
            bits, runs = m.bits_per_char(t), P.letter_digit_runs(t)
            rows.append({"kind": kind, "token": t, "bits": round(bits, 3), "runs": runs,
                         "over_floors": runs >= V.V2_MIN_RUNS and bits >= V.V2_THRESHOLD})
    return rows


def frontier() -> list[dict[str, Any]]:
    m = default_model()
    secrets = [s for _, s in P.short_secrets(P.SHORT_FAMILIES, V.N_PER_FAMILY, V.V2_TEST_SEED)]
    idents = [_ident(s) for s in V.BENIGN_CUED_V2]
    feats = {t: (P.letter_digit_runs(t), m.bits_per_char(t), bool(P.EXCLUDE_RE.match(t))) for t in secrets + idents}

    def hit(t, k, thr):
        r, b, ex = feats[t]
        return not ex and r >= k and b >= thr

    return [{"min_runs": k, "threshold": thr,
             "cued_recall": round(sum(hit(s, k, thr) for s in secrets) / len(secrets), 4),
             "benign_over_floors": sum(hit(t, k, thr) for t in idents)}
            for k in GRID_RUNS for thr in GRID_THRESHOLDS]


def run() -> dict[str, Any]:
    g = frontier()
    ok = [c for c in g if c["cued_recall"] >= V.V2_MIN_CUED_RECALL and c["benign_over_floors"] <= V.V2_MAX_BENIGN_FLAGS]
    return {"benign": benign_table(), "grid": g, "cells_passing_both": ok}
