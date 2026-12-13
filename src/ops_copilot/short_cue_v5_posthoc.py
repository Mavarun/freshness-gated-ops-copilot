"""Post-hoc reading of the Dec 13 context run (selects nothing; the 64 sentences and 24 fresh templates are now spent).

Two questions, both answered on the now-spent Dec 13 sets:

1. What sits right before the 7 fresh benign flags v5 kept, and before the secrets it lost? (the word before)
2. Would the opposite context signal - a hit only when a cue word (or cue pair) is *right before* the token,
   ``adjacent`` - have done better? It is computed here as a reading, not a pick: it was not pre-registered, and
   any claim for it needs another fresh set.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v5_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import CuedShortTokenDetector
from ops_copilot.short_cue_eval import redacted
from ops_copilot.short_cue_v5_design import words_before


class AdjacentCueDetector(CuedShortTokenDetector):
    """Dec 8's v2 token test, but the cue must be the word (or the pair) right before the token."""

    pattern = "<cued short-token detector, cue adjacent (post-hoc reading only)>"

    def cued(self, before: Sequence[str]) -> bool:
        w = list(before)
        return bool(w) and (w[-1] in C.CUE_WORDS or tuple(w[-2:]) in C.CUE_BIGRAMS)


def adjacent() -> AdjacentCueDetector:
    return AdjacentCueDetector(threshold=V2.V2_THRESHOLD, min_runs=V2.V2_MIN_RUNS)


def _arms() -> dict[str, tuple]:
    from ops_copilot.explain_redact import CUED_V2_PATTERNS, CUED_V5_PATTERNS, SENSITIVE_PATTERNS

    return {"v2": CUED_V2_PATTERNS, "v5": CUED_V5_PATTERNS,
            "adjacent": SENSITIVE_PATTERNS + (("random_token_short_cued_v5", adjacent()),)}


def _ident(s: str) -> str:
    return next(w for w in s.split() if P.SHAPE_RE.match(w))


def run(artifact: dict[str, Any]) -> dict[str, Any]:
    from ops_copilot.explain_redact import SENSITIVE_PATTERNS
    from ops_copilot.short_cue_v5_eval import _secrets

    arms = _arms()
    left = artifact["benign"]["v5"]
    before_left = {s: words_before(s, _ident(s))[-1] for s in left}
    lost = [t for t, r in artifact["fresh_templates"]["by_template"].items() if r["v5"] < r["v2"]]
    secrets = [s for _, s in _secrets()]
    out: dict[str, Any] = {"left_word_before": before_left, "lost_templates": lost,
                           "left_before_counts": dict(Counter(before_left.values()).most_common())}
    for key, templates in (("p1", C.CUED_TEMPLATES + V2.NEW_TEMPLATES), ("p3", V.FRESH_TEMPLATES_V5)):
        caught = {k: 0 for k in arms}
        per_t = {}
        for t in templates:
            row = {k: 0 for k in arms}
            for s in secrets:
                q = t.format(s=s).lower()
                for k, p in arms.items():
                    row[k] += s not in redacted(q, p)
            per_t[t] = row
            for k in arms:
                caught[k] += row[k]
        n = len(templates) * len(secrets)
        out[key] = {"n": n, **{f"rate_{k}": round(caught[k] / n, 4) for k in arms},
                    "adjacent_lost": [t for t, r in per_t.items() if r["adjacent"] < r["v2"]]}
    sets = {"n2": V.BENIGN_CUED_V5, "n2_prep": V.BENIGN_CUED_V5[:32], "n2_other": V.BENIGN_CUED_V5[32:],
            "hashes": V2.HASH_CUED}
    for key, ss in sets.items():
        base = {s: redacted(s, SENSITIVE_PATTERNS) for s in ss}
        out[key] = {"n": len(ss), **{k: [s for s in ss if redacted(s, p) != base[s]] for k, p in arms.items()}}
    return out
