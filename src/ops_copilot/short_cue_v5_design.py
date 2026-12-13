"""Design reading for a *context* signal around the token, on spent data only (2026-12-13; picks the cell the Dec 13 protocol freezes).

Dec 7-10 tried four token features (score, runs, name stems, version shape) on four fresh benign sets and all
failed: real product names overlap random 8-11 character strings in every feature of the token itself. Dec 10's
weakness named the next signal: the *words around* the token. In the spent benign sentences the name is the
object of a preposition (``password recovery on c9300l48 switches``), while in every cued paste template the
secret follows the credential word (or a label) directly (``my vault token {s} returns 403``).

Only spent data is read here:

- benign: the 212 sentences of Dec 7 (20), Dec 8 (64), Dec 9 (64) and Dec 10 (64), all spent; only those Dec 8's
  v2 detector flags matter (a context exclusion can only remove flags);
- positives: the 24 cued paste templates of Dec 7 / Dec 8 (spent; the secret's left context is fixed by the
  template, so the cost of a context rule on them is counted per template, not per secret);
- report only, needs the pinned raw pages: the Stack Exchange *train* split, every letter+digit 8-11 character
  token with a cue in its window (real text, not author-written), and the word right before it.

A priori, before any count (not a grid choice): ``to`` and ``as`` are in no list, because assignment phrases put
them right before a real secret (``reset the password to {s}``, ``use {s} as the token``).

Grid (fixed before it was run): preposition list ``core`` (on, for, in, with, from, via, using) or ``wide`` (core
plus at, by, of, into, onto, under, since, after, through, across, per, over, against, behind, within, inside)
x reach 1 (the word right before the token is in the list) or 2 (it is one of the two words before, and the word
between is not a cue word). Selection rule (fixed before it was run): among cells that suppress none of the 24
spent templates, the most spent v2 flags removed, then the shorter list, then reach 1.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_token_protocol as P

PREP_CORE = frozenset({"on", "for", "in", "with", "from", "via", "using"})
PREP_WIDE = PREP_CORE | frozenset({"at", "by", "of", "into", "onto", "under", "since", "after", "through", "across",
                                   "per", "over", "against", "behind", "within", "inside"})
NEVER = frozenset({"to", "as"})  # a priori: assignment phrases (see docstring)
LISTS = {"core": PREP_CORE, "wide": PREP_WIDE}
REACH = (1, 2)


def spent_sentences() -> list[str]:
    return list(C.BENIGN_CUED + V2.BENIGN_CUED_V2 + V3.BENIGN_CUED_V3 + V4.BENIGN_CUED_V4)


def spent_templates() -> list[str]:
    return list(C.CUED_TEMPLATES + V2.NEW_TEMPLATES)


def words_before(sentence: str, token: str) -> list[str]:
    """Stripped, lower-cased words before ``token`` (the detector's own tokenisation), nearest last."""
    from ops_copilot.secret_entropy import _RUN_RE, _strip_span

    out: list[str] = []
    for m in _RUN_RE.finditer(sentence):
        a, b = _strip_span(sentence, m.start(), m.end())
        w = sentence[a:b].lower()
        if w == token:
            return out
        out.append(w)
    raise ValueError(f"{token!r} not in {sentence!r}")


def prep_object(before: list[str], preps: frozenset[str], reach: int) -> bool:
    """True when the token reads as the object of a preposition in ``preps``.

    Reach 1: the word right before is in ``preps``. Reach 2: also the word two before, provided the word between
    is not a cue word (``password for admin {s}`` keeps the cue next to the secret, so it stays a paste).
    """
    if before and before[-1] in preps:
        return True
    if reach >= 2 and len(before) >= 2 and before[-2] in preps:
        return before[-1] not in C.CUE_WORDS
    return False


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


@lru_cache(maxsize=1)
def _spent() -> list[dict[str, Any]]:
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D

    rows = []
    for s in spent_sentences():
        t = _ident(s)
        b = words_before(s, t)
        rows.append({"token": t, "before": b[-2:], "flag": D.is_random(t) and D.cued(b)})
    return rows


def _template_before() -> list[list[str]]:
    mark = "zq9x7k2m4w"  # a placeholder token that is not in any template
    return [words_before(t.format(s=mark).lower(), mark)[-2:] for t in spent_templates()]


def grid() -> list[dict[str, Any]]:
    rows, flags, tb = [], [r for r in _spent() if r["flag"]], _template_before()
    for name, preps in LISTS.items():
        assert not preps & NEVER
        for reach in REACH:
            rem = [r["token"] for r in flags if prep_object(r["before"], preps, reach)]
            hurt = [i for i, b in enumerate(tb) if prep_object(b, preps, reach)]
            rows.append({"list": name, "reach": reach, "flags_removed": len(rem), "templates_hurt": len(hurt),
                         "removed": rem, "hurt": [spent_templates()[i] for i in hurt]})
    return rows


def select(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in rows if r["templates_hurt"] == 0]
    return min(ok, key=lambda r: (-r["flags_removed"], len(LISTS[r["list"]]), r["reach"]))


def run() -> dict[str, Any]:
    sp = _spent()
    flags = [r for r in sp if r["flag"]]
    rows = grid()
    best = select(rows)
    prev = Counter(r["before"][-1] if r["before"] else "^" for r in sp)
    return {"n_spent": len(sp), "n_spent_flags": len(flags), "n_templates": len(spent_templates()),
            "spent_word_before": dict(prev.most_common()),
            "spent_prep_share": round(sum(prep_object(r["before"], PREP_WIDE | NEVER, 1) for r in sp) / len(sp), 4),
            "template_word_before": [b[-1] for b in _template_before()],
            "n_cells": len(rows), "grid": rows, "selected": best,
            "left_after_selected": [r["token"] for r in flags if r["token"] not in best["removed"]]}


def se_train(raw_dir: Path) -> dict[str, Any]:
    """Report only (real text): cued 8-11 character tokens in the Stack Exchange train split and the word before."""
    from ops_copilot.qa_translation import clean_markdown, is_test
    from ops_copilot.secret_entropy import _RUN_RE, _strip_span
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D
    from ops_copilot.short_token_eval import SE_ANSWER_CHARS

    n = 0
    cued: list[dict[str, Any]] = []
    for f in sorted(raw_dir.glob("*.json.gz")):
        site = f.name.split("-")[0]
        for q in json.loads(gzip.decompress(f.read_bytes())).get("items", []):
            if is_test(site, int(q["question_id"])):
                continue
            texts = [q.get("title", "")] + [clean_markdown(a.get("body_markdown", ""))[:SE_ANSWER_CHARS]
                                           for a in (q.get("answers") or [])[:2]]
            for tx in texts:
                words: list[str] = []
                for m in _RUN_RE.finditer(tx):
                    a, b = _strip_span(tx, m.start(), m.end())
                    t = tx[a:b].lower()
                    if P.SHAPE_RE.match(t):
                        n += 1
                        if D.cued(words):
                            cued.append({"before": words[-1] if words else "^", "v2_flag": D.is_random(t)})
                    words.append(t)
    return {"split": "train", "n_tokens": n, "n_cued": len(cued),
            "n_cued_after_prep": sum(c["before"] in PREP_WIDE for c in cued),
            "n_v2_flagged": sum(c["v2_flag"] for c in cued),
            "word_before": dict(Counter(c["before"] for c in cued).most_common())}
