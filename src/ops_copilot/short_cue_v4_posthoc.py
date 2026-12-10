"""Post-hoc reading of the Dec 10 run (selects nothing; ``CUED_SHORT_TOKEN_V4`` stays off; the 64 sentences are now spent).

1. Why each of v2's fresh benign flags escaped the frozen shape: which part of
   ``stem{2,} + digits{1,5} + suffix{1,2} + digit{0,1}`` with stem < 4.5 bits/char it breaks.
2. The whole 288-cell design grid re-read on the fresh sets: fresh benign flags left and fresh cued
   recall (v2-judged secrets of seed 10101). If no cell reaches both bars, the failure is the signal, not
   the pick.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ops_copilot import short_cue_v4_design as D
from ops_copilot import short_cue_v4_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V4 as D4

_RUNS = re.compile(r"[a-z]+|\d+")


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def reason(token: str) -> str:
    """The first frozen-shape condition ``token`` breaks (stem, suffix, trailing digits, run count, stem score)."""
    runs = _RUNS.findall(token)
    if not runs[0].isalpha():
        return "starts with a digit"
    if len(runs[0]) < 2:
        return "1-letter stem"
    if len(runs) < 3 or len(runs) > 4:
        return f"{len(runs)} runs"
    if len(runs[1]) > 5:
        return "digit run > 5"
    if len(runs[2]) > 2:
        return "suffix >= 3 letters"
    if len(runs) == 4 and len(runs[3]) > 1:
        return "2+ trailing digits"
    if D4.model.bits_per_char(runs[0]) >= V.STEM_MAX_BITS:
        return "stem score >= 4.5"
    return "excluded"


def table() -> list[dict[str, Any]]:
    rows = []
    for lo, hi, kind in V.KINDS:
        for s in V.BENIGN_CUED_V4[lo:hi]:
            t = _ident(s)
            if D2.is_random(t):
                stem = _RUNS.findall(t)[0]
                rows.append({"kind": kind, "token": t, "reason": reason(t),
                             "stem_bits": round(D4.model.bits_per_char(stem), 2) if stem.isalpha() else None})
    return rows


def fresh_grid() -> dict[str, Any]:
    flags = [_ident(s) for s in V.BENIGN_CUED_V4 if D2.is_random(_ident(s))]
    dev = [s for _, s in P.short_secrets(P.SHORT_FAMILIES, V.N_PER_FAMILY, V.V4_TEST_SEED)]
    pos = [s for s in dev if D2.is_random(s)]
    cells = []
    for sm in D.STEM_MIN:
        for sx in D.SUFFIX_MAX:
            for tr in D.TRAIL_MAX:
                rx = D.shape_re(sm, sx, tr)
                for th in D.THRESHOLDS:
                    left = sum(not D.excluded(t, rx, th) for t in flags)
                    rec = (len(pos) - sum(D.excluded(s, rx, th) for s in pos)) / len(dev)
                    cells.append({"stem_min": sm, "suffix_max": sx, "trail_max": tr, "threshold": th,
                                  "fresh_left": left, "fresh_recall": round(rec, 4)})
    both = [c for c in cells if c["fresh_left"] <= V.V4_MAX_BENIGN_FLAGS and c["fresh_recall"] >= V.V4_MIN_CUED_RECALL]
    ok = [c for c in cells if c["fresh_recall"] >= V.V4_MIN_CUED_RECALL]
    return {"n_cells": len(cells), "n_fresh_flags": len(flags), "v2_recall_secrets": round(len(pos) / len(dev), 4),
            "cells_passing_both": len(both),
            "fewest_left_with_recall": min(ok, key=lambda c: (c["fresh_left"], -c["fresh_recall"])),
            "fewest_left_any": min(cells, key=lambda c: (c["fresh_left"], -c["fresh_recall"]))}


def run() -> dict[str, Any]:
    rows = table()
    return {"rows": rows, "reasons": dict(Counter(r["reason"] for r in rows).most_common()),
            "grid": fresh_grid()}
