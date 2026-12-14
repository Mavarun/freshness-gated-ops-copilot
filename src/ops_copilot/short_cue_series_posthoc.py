"""Post-hoc on the Dec 14 run and close-out reading for the cued short-secret series (selects nothing; every set is spent).

Three readings, written after the Dec 14 verdict:

1. **Series table** from the committed artifacts: the six fresh benign sets (Dec 7, 8, 9, 10, 13, 14), the rule each
   one tested, how many sentences it changed against its budget, and the fresh-template loss where measured.
2. **Both contexts at once** on the Dec 13 and Dec 14 fresh sets: a v2 hit vetoed by *either* the Dec 13 left
   rule or the Dec 14 right rule. Not a candidate (both sets are spent); it shows how far context alone could go.
3. **What context cannot see**: across all 340 spent benign cued sentences, the v2 flags that have neither a
   context preposition before them nor a plural head noun after them, and the words that sit around them.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_v5_protocol as V5
from ops_copilot import short_cue_v6_design as D
from ops_copilot import short_cue_v6_protocol as V6

ART = Path(__file__).resolve().parents[2] / "artifacts"
SERIES = (  # (date, artifact, arm key in its "benign" block, rule, budget)
    ("2026-12-07", "short_cue", "changed", "cue word in the 3 tokens before, >= 5.5 bits/char", 1),
    ("2026-12-08", "short_cue_v2", "changed", "v1 + >= 3 letter/digit runs", 3),
    ("2026-12-09", "short_cue_v3", "v3", "v2 + known-name stems", 3),
    ("2026-12-10", "short_cue_v4", "v4", "v2 + version shape", 3),
    ("2026-12-13", "short_cue_v5", "v5", "v2 + no hit after a preposition (left context)", 3),
    ("2026-12-14", "short_cue_v6", "v6", "v2 + no hit before a plural head noun (right context)", 3),
)


def series() -> list[dict[str, Any]]:
    rows = []
    for date, name, key, rule, budget in SERIES:
        a = json.loads((ART / f"{name}.json").read_text())
        b = a["benign"]
        rows.append({"date": date, "rule": rule, "n": b["n"], "changed": len(b[key]), "budget": budget,
                     "fresh_template_loss": a["result"].get("fresh_template_loss"), "ships": a["result"]["ships"]})
    return rows


def _detectors():
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D2
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V5 as D5
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V6 as D6

    return D2, D5, D6


def _flag(text: str, token: str) -> dict[str, bool]:
    """Whether v2 / v5 / v6 / both-contexts redact ``token`` inside ``text``."""
    D2, D5, D6 = _detectors()
    hit = {k: any(m.group().lower() == token.lower() for m in d.finditer(text))
           for k, d in (("v2", D2), ("v5", D5), ("v6", D6))}
    hit["both"] = hit["v5"] and hit["v6"]  # vetoed if either context vetoes
    return hit


def both_contexts() -> dict[str, Any]:
    from ops_copilot import short_token_protocol as P
    from ops_copilot.short_cue_v6_eval import _secrets

    out: dict[str, Any] = {}
    for label, ben, temps in (("dec13", V5.BENIGN_CUED_V5, V5.FRESH_TEMPLATES_V5),
                              ("dec14", V6.BENIGN_CUED_V6, V6.FRESH_TEMPLATES_V6)):
        b = {k: 0 for k in ("v2", "v5", "v6", "both")}
        for s in ben:
            t = next(w for w in s.split() if P.SHAPE_RE.match(w))
            for k, v in _flag(s, t).items():
                b[k] += v
        caught = {k: 0 for k in b}
        n = 0
        for _, sec in _secrets()[::10]:  # every 10th seed-14141 secret (90): a reading, not a decision
            for tmpl in temps:
                n += 1
                for k, v in _flag(tmpl.format(s=sec).lower(), sec).items():
                    caught[k] += v
        out[label] = {"benign_changed": b, "n_benign": len(ben), "n_pastes": n,
                      "recall": {k: round(v / n, 4) for k, v in caught.items()}}
    return out


def blind_spot() -> dict[str, Any]:
    from ops_copilot import short_cue_v5_design as D5d

    sents = D.spent_sentences() + list(V6.BENIGN_CUED_V6)
    left, after_w, before_w = [], Counter(), Counter()
    n_flags = 0
    for s in sents:
        t = D._ident(s)
        b, a = D.split_at(s, t)
        h = _flag(s, t)
        if not h["v2"]:
            continue
        n_flags += 1
        if h["both"]:
            left.append(s)
            after_w[a[0] if a else "$"] += 1
            before_w[b[-1] if b else "^"] += 1
    assert D5d.PREP_CORE == V5.CONTEXT_PREPS
    return {"n_sentences": len(sents), "n_v2_flags": n_flags, "n_left_by_both": len(left), "left": left,
            "word_before": dict(before_w.most_common()), "word_after": dict(after_w.most_common())}


def run() -> dict[str, Any]:
    return {"series": series(), "both_contexts": both_contexts(), "blind_spot": blind_spot()}
