"""Design reading for a *right-context* signal after the token, on spent data only (2026-12-14; picks the cell the Dec 14 protocol freezes).

Dec 13 tested the word right *before* the token and failed both ways: prepositions also introduce real secrets
(``password changed from {s}``) and verbs introduce names (``password sync uses ldap25ds``). Its weakness named the
untested side: what comes *after* the token. A product name is usually a modifier in front of its head noun, and
the head is plural when the sentence is about a fleet (``password resets ast2600bmc controllers``). A pasted secret
is a noun phrase on its own, so the word after it is a verb, a function word, a time word or the end of the text.
The overlap is a 3rd-person verb, which has the same ``-s`` shape as a plural (``apikey {s} returns unauthorized``),
so the rule also looks one word further: a verb is followed by its argument (a determiner, preposition, number,
adverb or participle), a head noun by a verb or the end.

Only spent data is read here:

- benign: the 276 spent sentences (Dec 7 20, Dec 8-10 64 each, Dec 13 64); only those Dec 8's v2 detector flags
  matter (a context veto can only remove flags);
- positives: the 48 spent paste templates (Dec 7 / Dec 8 24, Dec 13 fresh 24); the right context is fixed by the
  template, so the cost is counted per template, not per secret;
- report only, needs the pinned raw pages: the Stack Exchange *train* split, every cued letter+digit 8-11
  character token and the word right after it.

Written before any count (not grid choices): the plural shape is ``[a-z]+s`` not ending in ``ss`` / ``us`` /
``is`` (``class``, ``status``, ``this``); ``ARG_CORE`` is a closed list of English determiners, pronouns,
prepositions and particles, plus any word holding a digit (``returns 403``); ``ARG_WIDE`` adds the adverb /
participle shapes ``-ly``, ``-ing``, ``-ed``. Soft leak, disclosed: the author had read the spent templates.

Grid (fixed before it was run): argument list ``core`` or ``wide`` x minimum plural length 4 or 6 letters. Rule:
veto a hit when the word right after the token is plural-shaped and the word after that is not an argument (the end
of the text counts as not an argument). Selection rule (fixed before it was run): among cells that suppress none
of the 48 spent templates, the most spent v2 flags removed, then the shorter argument list, then length 4. If no
cell suppresses none, the fewest suppressed, then the same order.
"""

from __future__ import annotations

import gzip
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_cue_v5_protocol as V5
from ops_copilot import short_token_protocol as P

ARG_CORE = frozenset(
    "the a an this that these those my our your his her its their it them me us him to on in into onto for by with "
    "at from of off out up down over under after before against through not no never again back".split())
ARG_SHAPES_WIDE = ("ly", "ing", "ed")
LISTS = {"core": (), "wide": ARG_SHAPES_WIDE}
MIN_LEN = (4, 6)
_NOT_PLURAL = re.compile(r"(ss|us|is)$")


def spent_sentences() -> list[str]:
    return list(C.BENIGN_CUED + V2.BENIGN_CUED_V2 + V3.BENIGN_CUED_V3 + V4.BENIGN_CUED_V4 + V5.BENIGN_CUED_V5)


def spent_templates() -> list[str]:
    return list(C.CUED_TEMPLATES + V2.NEW_TEMPLATES + V5.FRESH_TEMPLATES_V5)


def words(text: str) -> list[str]:
    """The detector's own tokenisation: whitespace runs, edge punctuation stripped, lower-cased."""
    from ops_copilot.secret_entropy import _RUN_RE, _strip_span

    out = []
    for m in _RUN_RE.finditer(text):
        a, b = _strip_span(text, m.start(), m.end())
        if b > a:
            out.append(text[a:b].lower())
    return out


def split_at(text: str, token: str) -> tuple[list[str], list[str]]:
    """Words before and after ``token`` (first occurrence)."""
    w = words(text)
    i = w.index(token.lower())
    return w[:i], w[i + 1:]


def plural(word: str | None, min_len: int = 4) -> bool:
    return (word is not None and len(word) >= min_len and word.isalpha() and word.endswith("s")
            and not _NOT_PLURAL.search(word))


def argument(word: str | None, shapes: tuple[str, ...] = ()) -> bool:
    """True when ``word`` opens a verb's argument (closed list, a digit, or one of ``shapes``); None is the end."""
    if word is None:
        return False
    return word in ARG_CORE or any(ch.isdigit() for ch in word) or (bool(shapes) and word.endswith(shapes))


def head_noun_after(after: list[str], shapes: tuple[str, ...] = (), min_len: int = 4) -> bool:
    """True when the token reads as a modifier of a plural head noun (the veto)."""
    r1 = after[0] if after else None
    r2 = after[1] if len(after) > 1 else None
    return plural(r1, min_len) and not argument(r2, shapes)


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


@lru_cache(maxsize=1)
def _spent() -> list[dict[str, Any]]:
    from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2 as D

    rows = []
    for s in spent_sentences():
        t = _ident(s)
        b, a = split_at(s, t)
        rows.append({"token": t, "after": a[:2], "flag": D.is_random(t) and D.cued(b)})
    return rows


MARK = "zq9x7k2m4w"  # a placeholder token that is not in any template


def _template_after() -> list[list[str]]:
    out = []
    for t in spent_templates():
        w = words(t.format(s=MARK).lower())
        out.append(w[w.index(MARK) + 1:][:2] if MARK in w else [])  # 'token={s}' glues the secret to its cue
    return out


def grid() -> list[dict[str, Any]]:
    rows, flags, ta = [], [r for r in _spent() if r["flag"]], _template_after()
    for name, shapes in LISTS.items():
        for n in MIN_LEN:
            rem = [r["token"] for r in flags if head_noun_after(r["after"], shapes, n)]
            hurt = [spent_templates()[i] for i, a in enumerate(ta) if head_noun_after(a, shapes, n)]
            rows.append({"list": name, "min_len": n, "flags_removed": len(rem), "templates_hurt": len(hurt),
                         "removed": rem, "hurt": hurt})
    return rows


def select(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return min(rows, key=lambda r: (r["templates_hurt"], -r["flags_removed"], len(LISTS[r["list"]]), r["min_len"]))


def run() -> dict[str, Any]:
    sp = _spent()
    flags = [r for r in sp if r["flag"]]
    rows = grid()
    best = select(rows)
    return {"n_spent": len(sp), "n_spent_flags": len(flags), "n_templates": len(spent_templates()),
            "flag_word_after": dict(Counter(r["after"][0] if r["after"] else "$" for r in flags).most_common()),
            "flag_plural_after": sum(plural(r["after"][0] if r["after"] else None) for r in flags),
            "template_word_after": [a[0] if a else "$" for a in _template_after()],
            "n_cells": len(rows), "grid": rows, "selected": best,
            "left_after_selected": [r["token"] for r in flags if r["token"] not in best["removed"]]}


def se_train(raw_dir: Path) -> dict[str, Any]:
    """Report only (real text): cued 8-11 character tokens in the Stack Exchange train split and the word after."""
    from ops_copilot.qa_translation import clean_markdown, is_test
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
                w = words(tx)
                for i, t in enumerate(w):
                    if P.SHAPE_RE.match(t):
                        n += 1
                        if D.cued(w[:i]):
                            a = w[i + 1:i + 3]
                            cued.append({"after": a[0] if a else "$", "veto": head_noun_after(a, ARG_SHAPES_WIDE)})
    return {"split": "train", "n_tokens": n, "n_cued": len(cued), "n_cued_head_noun": sum(c["veto"] for c in cued),
            "word_after": dict(Counter(c["after"] for c in cued).most_common())}
