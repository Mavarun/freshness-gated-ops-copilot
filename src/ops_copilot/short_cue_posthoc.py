"""Post-hoc reading of the Dec 7 cued short-token run (selects nothing; ``CUED_SHORT_TOKEN`` stays off).

1. The 20 benign cued sentences: each identifier's score and letter / digit runs, and whether the
   Dec 6 run floor (>= 4 runs) would have dropped it.
2. A sensitivity grid over (run floor, threshold): cued recall on the seed 7070 secrets vs benign
   identifiers over the floors (token level, the cue window ignored, so an upper bound on sentences
   changed: aes256gcm and hmacsha256 pass the score but their cue sits 4 tokens back). Reported only; a cell chosen from it would be fitted to the 20 sentences that
   just failed the bar.
3. Why C2 could not fail: cued short tokens per Stack Exchange split (the rule only fires after a
   cue, and outside text almost never puts a credential word before a short token).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import default_model

GRID_RUNS = (0, 2, 3, 4)
GRID_THRESHOLDS = (5.0, 5.5, 6.0, 6.5)


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def benign_table() -> list[dict[str, Any]]:
    m = default_model()
    rows = []
    for s in C.BENIGN_CUED:
        t = _ident(s)
        bits, runs = m.bits_per_char(t), P.letter_digit_runs(t)
        rows.append({"sentence": s, "token": t, "bits": round(bits, 3), "runs": runs,
                     "score_passes": bits >= C.CUE_THRESHOLD, "dec6_run_floor_drops": runs < P.MIN_RUNS})
    return rows


def grid() -> list[dict[str, Any]]:
    m = default_model()
    secrets = [s for _, s in P.short_secrets(P.SHORT_FAMILIES, C.N_PER_FAMILY, C.TEST_SEED)]
    idents = [_ident(s) for s in C.BENIGN_CUED]

    def hit(t, k, thr):
        return not P.EXCLUDE_RE.match(t) and P.letter_digit_runs(t) >= k and m.bits_per_char(t) >= thr

    return [{"min_runs": k, "threshold": thr,
             "cued_recall": round(sum(hit(s, k, thr) for s in secrets) / len(secrets), 4),
             "benign_over_floor": sum(hit(t, k, thr) for t in idents)}
            for k in GRID_RUNS for thr in GRID_THRESHOLDS]


def run(raw_dir: Path | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"benign": benign_table(), "grid": grid()}
    if raw_dir is not None:
        from ops_copilot.short_cue_eval import outside

        out["outside_cued"] = {sp: {k: o[k] for k in ("n_tokens", "n_cued", "cued_distinct", "n_flagged")}
                               for sp in ("train", "test") for o in [outside(raw_dir, sp)]}
    return out
