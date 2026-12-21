"""Corpus-conditioned whole-query rewrite (Dec 21 protocol, `whole_query_rewrite_protocol`).

For a query the shipped pipeline refused as ungrounded or without evidence, find every unsupported span
(slot) and replace all slots together with corpus wording: the combination whose fully rewritten query is
closest (TF-IDF cosine) to a corpus unit that holds every anchor word of the typed query. The rewritten query
is then decided by the unchanged shipped gates (see `Copilot.ask`). Corpus text only; no eval file.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ops_copilot.text import NON_SALIENT, SENTENCE_RE, fold_token, tokenize
from ops_copilot.whole_query_rewrite_protocol import MAX_SLOTS, MIN_CANDIDATE_LEN, PARTICLES, TOP_K

_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]*")


@dataclass(frozen=True)
class Slot:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class RewriteResult:
    text: str
    slots: tuple[str, ...] = ()
    replacements: tuple[str, ...] = ()
    identity_score: float = 0.0
    score: float = 0.0
    changed: bool = False
    mappings: tuple[tuple[str, str], ...] = field(default_factory=tuple)


def _identifier(word: str) -> bool:
    return any(ch.isdigit() or ch == "_" for ch in word)


class WholeQueryRewriter:
    """Build slots and the joint corpus-scored rewrite for one typed query."""

    def __init__(self, documents: Iterable) -> None:
        docs = list(documents)
        self.vocab: set[str] = set()
        units: list[str] = []
        for d in docs:
            for t in tokenize(d.title + " " + d.body):
                self.vocab.add(t.lower())
                self.vocab.add(fold_token(t))
            units.append(d.title)
            for para in d.body.split("\\n\\n"):
                units.extend(s.strip() for s in SENTENCE_RE.split(para) if s.strip())
            units.append(d.title + " " + d.body)
        self.units = units
        self.unit_tokens = [frozenset(fold_token(t) for t in tokenize(u)) for u in units]
        self.vectorizer = TfidfVectorizer(
            tokenizer=lambda t: [fold_token(x) for x in tokenize(t)], lowercase=True,
            token_pattern=None, sublinear_tf=True,
        )
        self.matrix = self.vectorizer.fit_transform(units)
        uni = sorted(w for w in self.vocab if w.isalpha() and len(w) >= MIN_CANDIDATE_LEN
                     and w not in NON_SALIENT)
        bigrams: set[str] = set()
        uniset = set(uni)
        for u in units:
            toks = [t.lower() for t in _TOKEN_RE.findall(u)]
            for a, b in zip(toks, toks[1:]):
                if a in uniset and b in uniset:
                    bigrams.add(f"{a} {b}")
        self.candidates = uni + sorted(bigrams)

    def known(self, word: str) -> bool:
        return word.lower() in self.vocab or fold_token(word) in self.vocab

    def slots(self, query: str, missing_terms: Iterable[str] = ()) -> list[Slot]:
        missing = {fold_token(m.lower()) for m in missing_terms} | {m.lower() for m in missing_terms}
        toks = list(_TOKEN_RE.finditer(query))
        words = [m.group(0) for m in toks]
        unsupported = []
        for w in words:
            lw = w.lower()
            if _identifier(w):
                unsupported.append(False)
            elif lw in missing or fold_token(lw) in missing:
                unsupported.append(True)
            else:
                unsupported.append(not self.known(w) and lw not in NON_SALIENT and len(lw) >= 2)
        spans: list[tuple[int, int]] = []
        i = 0
        while i < len(words):
            if not unsupported[i]:
                i += 1
                continue
            j = i
            while True:
                if (j + 1 < len(words) and unsupported[j + 1]
                        and query[toks[j].end():toks[j + 1].start()] == " "):
                    j += 1
                    continue
                if (j + 1 < len(words) and words[j + 1].lower() in PARTICLES
                        and query[toks[j].end():toks[j + 1].start()] == " "):
                    j += 1
                    continue
                break
            spans.append((i, j))
            i = j + 1
        return [Slot(toks[a].start(), toks[b].end(), query[toks[a].start():toks[b].end()]) for a, b in spans]

    def anchors(self, query: str, slots: list[Slot]) -> frozenset[str]:
        out = set()
        for m in _TOKEN_RE.finditer(query):
            if any(s.start <= m.start() < s.end for s in slots):
                continue
            lw = m.group(0).lower()
            if lw in NON_SALIENT:
                continue
            out.add(fold_token(lw))
        return frozenset(out)

    def _unit_mask(self, anchors: frozenset[str]) -> np.ndarray:
        return np.array([anchors <= ut for ut in self.unit_tokens], dtype=bool)

    def score(self, queries: list[str], mask: np.ndarray) -> np.ndarray:
        if not mask.any() or not queries:
            return np.zeros(len(queries))
        sims = (self.vectorizer.transform(queries) @ self.matrix.T).toarray()
        return sims[:, mask].max(axis=1)

    @staticmethod
    def _replace(query: str, slots: list[Slot], combo: tuple[str, ...]) -> str:
        parts, cursor = [], 0
        for s, c in zip(slots, combo):
            parts.append(query[cursor:s.start])
            parts.append(c)
            cursor = s.end
        parts.append(query[cursor:])
        return "".join(parts)

    def rewrite(self, query: str, missing_terms: Iterable[str] = ()) -> RewriteResult:
        slots = self.slots(query, missing_terms)
        if not slots or len(slots) > MAX_SLOTS:
            return RewriteResult(query, tuple(s.text for s in slots))
        mask = self._unit_mask(self.anchors(query, slots))
        identity = tuple(s.text for s in slots)
        options: list[list[str]] = []
        for k, s in enumerate(slots):
            pool = [c for c in self.candidates if c != s.text.lower()]
            qs = [self._replace(query, slots, identity[:k] + (c,) + identity[k + 1:]) for c in pool]
            sc = self.score(qs, mask)
            order = sorted(range(len(pool)), key=lambda i: (-round(float(sc[i]), 6), pool[i]))
            options.append([s.text] + [pool[i] for i in order[:TOP_K]])
        combos = list(itertools.product(*options))
        qs = [self._replace(query, slots, c) for c in combos]
        sc = self.score(qs, mask)
        ident_score = float(sc[combos.index(identity)])
        best = min(range(len(combos)), key=lambda i: (
            -round(float(sc[i]), 6),
            sum(c != identity[k] for k, c in enumerate(combos[i])),
            qs[i],
        ))
        changed = combos[best] != identity and float(sc[best]) > ident_score
        return RewriteResult(
            text=qs[best] if changed else query,
            slots=identity,
            replacements=tuple(combos[best]),
            identity_score=ident_score,
            score=float(sc[best]),
            changed=changed,
            mappings=tuple((identity[k], c) for k, c in enumerate(combos[best]) if c != identity[k])
            if changed else (),
        )
