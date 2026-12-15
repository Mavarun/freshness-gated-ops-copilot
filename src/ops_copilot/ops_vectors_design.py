"""Design reading for the ops-usage vectors, on dev synonym pairs only (never the held-out ones).

For every dev pair of the synonym split, each novel dev word of the replacement is looked up in a
neighbour function (word -> ranked corpus words with cosine). A *hit* is a top-1 corpus word that is
a content word of the key the replacement stood in for (``ops_vectors`` maps a query word onto a
corpus word, so this is exactly the substitution grounding would make). Reported per resource:
coverage (the word has any neighbour), top-1 hits, hits within the top 3, and the cosines of top-1
hits vs top-1 misses (where a floor could separate them).

``choose_cell`` picks the (window, dim) cell of the design grid by a rule fixed here before the grid
ran: most top-1 hits, ties to the larger top-1 hit-minus-miss median cosine gap, then the smaller
window, then the smaller dim. ``choose_floor`` picks the cosine floor for the chosen cell: the
smallest floor on a 0.05 grid at which top-1 misses that clear it are at most top-1 hits that clear
it (precision >= 0.5 on dev words, the Nov 6 anchor-precision bar), and at least 1 hit survives.
"""

from __future__ import annotations

from statistics import median
from typing import Callable, Iterable

from ops_copilot.synonym_split import DEV, PAIR_SEP, load_split
from ops_copilot.text import content_tokens, fold_token, normalize_text

Lookup = Callable[[str], list]
FLOOR_GRID = tuple(round(0.30 + 0.05 * i, 2) for i in range(12))  # 0.30 .. 0.85


def dev_items(split: dict | None = None) -> list[dict]:
    """(pair, dev word, key content words) for every novel dev word of every dev pair."""
    split = split or load_split()
    dev_words = set(split["dev_words"])
    out = []
    for pair in split[f"{DEV}_pairs"]:
        key, repl = (s.strip() for s in pair.split(PAIR_SEP, 1))
        key_toks = set(content_tokens(normalize_text(key)))
        for tok in content_tokens(normalize_text(repl)):
            if tok in dev_words and tok not in key_toks:
                out.append({"pair": pair, "word": tok, "key": sorted(key_toks)})
    return out


def _is_key(cand: str, key: Iterable[str]) -> bool:
    k = set(key) | {fold_token(x) for x in key}
    return cand in k or fold_token(cand) in k


def read(lookup: Lookup, items: list[dict], top: int = 3) -> dict:
    rows, hit_cos, miss_cos = [], [], []
    for it in items:
        nb = list(lookup(it["word"]) or [])
        top1 = nb[0] if nb else None
        hit = bool(top1 and _is_key(top1[0], it["key"]))
        in_top = any(_is_key(w, it["key"]) for w, _ in nb[:top])
        if top1:
            (hit_cos if hit else miss_cos).append(float(top1[1]))
        rows.append({**it, "top1": top1[0] if top1 else None, "cos": float(top1[1]) if top1 else None,
                     "hit": hit, "in_top3": in_top})
    return {"n": len(items), "covered": sum(r["top1"] is not None for r in rows), "hits": sum(r["hit"] for r in rows),
            "in_top3": sum(r["in_top3"] for r in rows),
            "hit_cos_median": median(hit_cos) if hit_cos else None,
            "miss_cos_median": median(miss_cos) if miss_cos else None, "rows": rows}


def choose_cell(readings: dict[tuple[int, int], dict]) -> tuple[int, int]:
    def gap(r):
        if r["hit_cos_median"] is None or r["miss_cos_median"] is None:
            return float("-inf")
        return r["hit_cos_median"] - r["miss_cos_median"]

    return min(readings, key=lambda c: (-readings[c]["hits"], -gap(readings[c]), c[0], c[1]))


def floor_curve(reading: dict, grid=FLOOR_GRID) -> list[dict]:
    out = []
    for f in grid:
        h = sum(1 for r in reading["rows"] if r["hit"] and r["cos"] is not None and r["cos"] >= f)
        m = sum(1 for r in reading["rows"] if not r["hit"] and r["cos"] is not None and r["cos"] >= f)
        out.append({"floor": f, "hits": h, "misses": m})
    return out


def choose_floor(reading: dict, grid=FLOOR_GRID) -> float | None:
    for row in floor_curve(reading, grid):
        if row["hits"] >= 1 and row["misses"] <= row["hits"]:
            return row["floor"]
    return None
