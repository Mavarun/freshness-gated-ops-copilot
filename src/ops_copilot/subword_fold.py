"""Corpus-only surface-form fold (Dec 17 protocol, ``subword_fold_protocol``).

A query rewrite that runs before every gate, like the Dec 16 WordNet fold, but with no outside resource:
an unknown word is rewritten only when it is a corpus word *spelled another way* - joined (``e-mail`` ->
``email``), abbreviated (``prod`` -> ``production``) or a closed compound of two corpus words
(``datastore`` -> ``data store``). Everything is derived from the corpus text at construction time.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

from ops_copilot.subword_fold_protocol import EXCLUDED, INFLECTIONS, MIN_ABBREV, MIN_EXTRA, MIN_PART
from ops_copilot.text import STOPWORDS, fold_token, tokenize

_TOKEN_RE = re.compile(r"[A-Za-z0-9_'-]+")


@dataclass(frozen=True)
class FoldResult:
    text: str
    mappings: tuple[tuple[str, str, str], ...] = field(default_factory=tuple)  # (span, target, rule)


class SubwordFold:
    """Rewrite unknown spans that are corpus words written another way."""

    def __init__(self, corpus_texts: Iterable[str]) -> None:
        texts = list(corpus_texts)
        self.vocab: set[str] = set()
        for t in texts:
            for tok in tokenize(t):
                self.vocab.add(tok)
                self.vocab.add(fold_token(tok))
        self.corpus_lower = " ".join(" ".join(t.lower().split()) for t in texts)
        # alphabetic corpus words only are targets of abbreviation / split
        self.words = sorted(w for w in self.vocab if w.isalpha())

    def known(self, word: str) -> bool:
        return word in self.vocab or fold_token(word) in self.vocab

    @staticmethod
    def _blocked(word: str) -> bool:
        return any(ch.isdigit() or ch == "_" for ch in word) or word in EXCLUDED

    def join(self, words: list[str]) -> str | None:
        if len(words) == 2:
            if " ".join(words) in self.corpus_lower:
                return None
            cand = "".join(words)
        else:
            w = words[0]
            if "-" not in w or self.known(w):
                return None
            cand = w.replace("-", "")
        cand = cand.replace("-", "")
        return cand if cand in self.vocab and cand.isalpha() else None

    def abbreviation(self, w: str) -> str | None:
        if len(w) < MIN_ABBREV or not w.isalpha():
            return None
        cands = set()
        for v in self.words:
            if v.startswith(w) and v != w and v[len(w):] not in INFLECTIONS:
                cands.add(fold_token(v))
        if len(cands) != 1:
            return None
        target = next(iter(cands))
        return target if len(target) >= len(w) + MIN_EXTRA else None

    def split(self, w: str) -> str | None:
        if not w.isalpha():
            return None
        pairs = []
        for i in range(MIN_PART, len(w) - MIN_PART + 1):
            a, b = w[:i], w[i:]
            if a in STOPWORDS or b in STOPWORDS:
                continue
            if self.known(a) and self.known(b):
                pairs.append(f"{a} {b}")
        return pairs[0] if len(pairs) == 1 else None

    def _one(self, w: str) -> tuple[str, str] | None:
        if w in STOPWORDS or self.known(w):
            return None
        for rule, fn in (("join", lambda x: self.join([x])), ("abbreviation", self.abbreviation),
                         ("split", self.split)):
            t = fn(w)
            if t is not None:
                return t, rule
        return None

    def apply(self, query: str) -> FoldResult:
        toks = list(_TOKEN_RE.finditer(query))
        pieces, mappings, cursor, i = [], [], 0, 0
        while i < len(toks):
            hit = None
            for n in (2, 1):
                if i + n > len(toks):
                    continue
                span = toks[i:i + n]
                words = [m.group(0).lower() for m in span]
                if any(self._blocked(w) for w in words):
                    continue
                if n == 2:
                    if query[span[0].end():span[1].start()] != " ":
                        continue
                    t = self.join(words)
                    if t is not None:
                        hit = (n, t, "join")
                        break
                else:
                    r = self._one(words[0])
                    if r is not None:
                        hit = (1, r[0], r[1])
                        break
            if hit is None:
                i += 1
                continue
            n, target, rule = hit
            span = toks[i:i + n]
            pieces.append(query[cursor:span[0].start()])
            pieces.append(target)
            cursor = span[-1].end()
            mappings.append((" ".join(m.group(0).lower() for m in span), target, rule))
            i += n
        pieces.append(query[cursor:])
        return FoldResult("".join(pieces), tuple(mappings))
