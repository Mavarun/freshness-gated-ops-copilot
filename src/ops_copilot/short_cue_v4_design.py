"""Design reading for a version-shape signal, on spent data only (2026-12-10; picks the cell the Dec 10 protocol freezes).

Dec 9's weakness: names with a version or part number after a credential word (``suse15sp5``, ``rtx3090ti``)
look random to the character model, and a stem *list* cannot cover unseen name families (Good-Turing missing
mass 0.207). The proposed signal is a *shape*, not a list: a letter stem, one digit run, a short letter suffix
and at most a short trailing digit run (``isr4331k9`` = ``isr`` + ``4331`` + ``k`` + ``9``), where the stem
itself reads like a word to the shipped character model (low bits per character). It needs no vocabulary, so
it can in principle reach names it has never seen.

Only spent data is read here:

- benign: the 148 identifiers of Dec 7's 20, Dec 8's 64 and Dec 9's 64 benign cued sentences (all spent);
  only those Dec 8's v2 detector flags matter (a shape exclusion can only remove flags);
- positives: a design seed ``DESIGN_SEED`` (never a test seed) of synthetic short secrets, 1,000 per gated
  family, judged by the v2 detector alone (the cue is in the window by construction in every template).

Grid (fixed before it was run): stem >= 1 / 2 / 3 letters; suffix 1-2 / 1-3 / 1-4 / 1-5 letters; trailing digit
run <= 1 / <= 2; digit run 1-5; stem score < 4.0, 4.1, ..., 5.0 bits per character, or no stem score.
Selection rule (fixed before it was run): among cells whose design recall stays >= ``DESIGN_MIN_RECALL``
(0.905, i.e. a 0.005 margin over the 0.90 test bar), take the most spent v2 flags removed, then the fewest
design positives lost, then the simpler cell (longer minimum stem, shorter suffix, shorter trailing run, lower
threshold). Nothing here touches the fresh Dec 10 sets, which are written in the protocol after this reading.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_token_protocol as P

DESIGN_SEED = 424242
DESIGN_PER_FAMILY = 1000
DESIGN_MIN_RECALL = 0.905
STEM_MIN = (1, 2, 3)
SUFFIX_MAX = (2, 3, 4, 5)
TRAIL_MAX = (1, 2)
THRESHOLDS = tuple(round(4.0 + 0.1 * i, 1) for i in range(11)) + (None,)


def shape_re(stem_min: int, suffix_max: int, trail_max: int) -> re.Pattern:
    """Letter stem, 1-5 digits, a 1..``suffix_max`` letter suffix, then at most ``trail_max`` digits."""
    return re.compile(r"^([a-z]{%d,})(\d{1,5})([a-z]{1,%d})\d{0,%d}$" % (stem_min, suffix_max, trail_max))


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def spent_identifiers() -> list[str]:
    return [_ident(s) for s in C.BENIGN_CUED + V2.BENIGN_CUED_V2 + V3.BENIGN_CUED_V3]


@lru_cache(maxsize=1)
def _data() -> tuple[list[str], list[str], int]:
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D

    flags = [t for t in spent_identifiers() if D.is_random(t)]
    dev = [s for _, s in P.short_secrets(P.SHORT_FAMILIES, DESIGN_PER_FAMILY, DESIGN_SEED)]
    pos = [s for s in dev if D.is_random(s)]
    return flags, pos, len(dev)


def excluded(token: str, rx: re.Pattern, threshold: float | None) -> bool:
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D

    m = rx.match(token)
    if not m:
        return False
    return threshold is None or D.model.bits_per_char(m.group(1)) < threshold


def grid() -> list[dict[str, Any]]:
    flags, pos, n = _data()
    rows = []
    for sm in STEM_MIN:
        for sx in SUFFIX_MAX:
            for tr in TRAIL_MAX:
                rx = shape_re(sm, sx, tr)
                for th in THRESHOLDS:
                    rem = [t for t in flags if excluded(t, rx, th)]
                    lost = sum(excluded(s, rx, th) for s in pos)
                    rows.append({"stem_min": sm, "suffix_max": sx, "trail_max": tr, "threshold": th,
                                 "flags_removed": len(rem), "pos_lost": lost,
                                 "recall": round((len(pos) - lost) / n, 4), "removed": rem})
    return rows


def select(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in rows if r["recall"] >= DESIGN_MIN_RECALL]
    return min(ok, key=lambda r: (-r["flags_removed"], r["pos_lost"], -r["stem_min"], r["suffix_max"],
                                  r["trail_max"], 99 if r["threshold"] is None else r["threshold"]))


def run() -> dict[str, Any]:
    flags, pos, n = _data()
    rows = grid()
    best = select(rows)
    no_score = [r for r in rows if r["threshold"] is None]
    return {"design_seed": DESIGN_SEED, "n_design": n, "v2_recall": round(len(pos) / n, 4),
            "n_spent": len(spent_identifiers()), "spent_v2_flags": flags, "n_cells": len(rows),
            "selected": best, "left_after_selected": [t for t in flags if t not in best["removed"]],
            "best_no_score": max(no_score, key=lambda r: (r["recall"], r["flags_removed"])),
            "shape_only_max_removed": max(no_score, key=lambda r: r["flags_removed"])}
