"""Post-hoc reading of the Dec 6 short-token run (selects nothing; ``RANDOM_TOKEN_SHORT`` stays off).

1. Why recall stops at 0.65: which floor drops each missed fresh secret (run count first, then score).
2. What the 13 outside flags are: a fixed, rule-based class per token (hex-only, crypto/OS names
   with a vocabulary stem, durations, other).
3. Train vs test: the same rule's rate on the Stack Exchange train split the rule was shaped on.
4. A sensitivity grid over (min runs, threshold) on both splits. Reported only; choosing a cell from
   it after seeing the test split would be fitting the test.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import default_model
from ops_copilot.short_token_eval import outside_tokens

HEX_ONLY = re.compile(r"^[0-9a-f]+$")
DURATION = re.compile(r"^\d+h\d+min\d+s$|^\d+h\d+m\d+s$")
GRID_RUNS = (3, 4, 5, 6)
GRID_THRESHOLDS = (4.5, 5.0, 5.5, 6.0)


def miss_reasons() -> dict[str, dict[str, int]]:
    m = default_model()
    out: dict[str, dict[str, int]] = {}
    for fam, s in P.short_secrets(P.SHORT_FAMILIES, P.N_PER_FAMILY, P.TEST_SEED):
        r = out.setdefault(fam, {"runs_below_floor": 0, "score_below_floor": 0, "excluded_shape": 0, "caught": 0})
        if P.EXCLUDE_RE.match(s):
            r["excluded_shape"] += 1
        elif P.letter_digit_runs(s) < P.MIN_RUNS:
            r["runs_below_floor"] += 1
        elif m.bits_per_char(s) < P.SHORT_THRESHOLD:
            r["score_below_floor"] += 1
        else:
            r["caught"] += 1
    return out


def flag_class(tok: str) -> str:
    if HEX_ONLY.match(tok):
        return "hex-only (hash / id fragment)"
    if DURATION.match(tok):
        return "duration"
    if re.match(r"^(secp|sles|rhel|win|ubuntu)", tok):
        return "named standard / OS release"
    return "other (random-looking)"


def _rate(toks: list[str], runs: int, thr: float, m) -> float:
    hit = [t for t in toks if not P.EXCLUDE_RE.match(t) and P.letter_digit_runs(t) >= runs
           and m.bits_per_char(t) >= thr]
    return round(len(hit) / max(len(toks), 1), 4)


def run(raw_dir: Path, flagged: list[str]) -> dict[str, Any]:
    m = default_model()
    train, test = outside_tokens(raw_dir, "train"), outside_tokens(raw_dir, "test")
    secrets = [s for _, s in P.short_secrets(P.SHORT_FAMILIES, P.N_PER_FAMILY, P.TEST_SEED)]
    grid = []
    for k in GRID_RUNS:
        for t in GRID_THRESHOLDS:
            grid.append({"min_runs": k, "threshold": t, "recall": _rate(secrets, k, t, m),
                         "train_rate": _rate(train, k, t, m), "test_rate": _rate(test, k, t, m)})
    test_flags = [t for t in test if t in set(flagged)]
    classes: dict[str, int] = {}
    for t in test_flags:
        classes[flag_class(t)] = classes.get(flag_class(t), 0) + 1
    return {
        "miss_reasons": miss_reasons(),
        "flag_classes": classes,
        "flag_class_of": {t: flag_class(t) for t in sorted(set(flagged))},
        "n_train_tokens": len(train),
        "train_rate": _rate(train, P.MIN_RUNS, P.SHORT_THRESHOLD, m),
        "n_test_tokens": len(test),
        "test_rate": _rate(test, P.MIN_RUNS, P.SHORT_THRESHOLD, m),
        "grid": grid,
    }
