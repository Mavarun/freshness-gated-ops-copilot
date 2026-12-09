"""Post-hoc reading of the Dec 9 run (selects nothing; ``CUED_SHORT_TOKEN_V3`` stays off; the 64 sentences are now spent).

1. Each fresh benign identifier: kind, stem, whether the stem is in the vocabulary (and from which source),
   and whether v2 / v3 flag it.
2. Coverage: how many fresh stems the vocabulary knows at all, by kind. A stem rule can only remove flags
   whose stem it knows, so this bounds any vocabulary of this recipe.
3. Good-Turing missing mass of the Stack Exchange train stems (singleton stems / stemmed tokens): the
   estimated chance that the next name's stem was never seen. A vocabulary of this size cannot be "nearly
   complete" if this is large.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from ops_copilot import short_cue_v3_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.name_stems import _load
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2, CUED_SHORT_RANDOM_TOKEN_V3


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def table() -> list[dict[str, Any]]:
    a = _load()
    rows = []
    for lo, hi, kind in V.KINDS:
        for s in V.BENIGN_CUED_V3[lo:hi]:
            t = _ident(s)
            st = V.leading_stem(t)
            src = ("train+spent" if st in a["train_stems"] and st in a["spent_stems"] else
                   "train" if st in a["train_stems"] else "spent" if st in a["spent_stems"] else None)
            rows.append({"kind": kind, "token": t, "stem": st, "stem_source": src,
                         "v2_flag": CUED_SHORT_RANDOM_TOKEN_V2.is_random(t),
                         "v3_flag": CUED_SHORT_RANDOM_TOKEN_V3.is_random(t)})
    return rows


def run() -> dict[str, Any]:
    rows = table()
    by_kind: dict[str, dict[str, int]] = {}
    for r in rows:
        k = by_kind.setdefault(r["kind"], {"n": 0, "stem_known": 0, "v2_flags": 0, "v3_flags": 0})
        k["n"] += 1
        k["stem_known"] += r["stem_source"] is not None
        k["v2_flags"] += r["v2_flag"]
        k["v3_flags"] += r["v3_flag"]
    tr = Counter(_load()["train_stems"])
    n_tok = sum(tr.values())
    singles = sum(1 for c in tr.values() if c == 1)
    return {"rows": rows, "by_kind": by_kind,
            "stem_known": sum(r["stem_source"] is not None for r in rows),
            "v2_flags_stem_known": sum(r["v2_flag"] and r["stem_source"] is not None for r in rows),
            "v2_flags_no_stem": sorted(r["token"] for r in rows if r["v2_flag"] and r["stem"] is None),
            "good_turing": {"stemmed_train_tokens": n_tok, "singleton_stems": singles,
                            "missing_mass": round(singles / n_tok, 4)}}
