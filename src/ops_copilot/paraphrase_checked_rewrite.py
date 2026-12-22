"""Paraphrase-checked whole-query rewrite (Dec 22 protocol, paraphrase_checked_rewrite_protocol).

The Dec 21 joint whole-query choice, with two additions fixed by the Dec 22 protocol:

* skip: an imperative / request query (write_mood.analyze_mood) or a credential-seeking query
  (credential_request) is never rewritten;
* paraphrase check: each slot may only be replaced by a candidate that an independent offline signal
  supports as a paraphrase of the slot. A word supports another word when they fold together, when the
  corpus surface-form rules rewrite one to the other, when one of the five resource-agreement proposers
  lists one for the other, or when the Datamuse means-like table lists one under the other. Every slot
  word and every replacement word must be supported.

Reads the corpus text, the typed query, the grounder's missing terms and committed offline resource
tables only; no eval file.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Iterable

from ops_copilot.credential_request import is_credential_request, is_imperative_credential_request
from ops_copilot.paraphrase_checked_rewrite_protocol import SKIP_MOODS
from ops_copilot.resource_agreement import default_proposers
from ops_copilot.subword_fold import SubwordFold
from ops_copilot.text import fold_token
from ops_copilot.whole_query_rewrite import RewriteResult, Slot, WholeQueryRewriter
from ops_copilot.whole_query_rewrite_protocol import MAX_SLOTS, TOP_K
from ops_copilot.write_mood import analyze_mood

_WORD_RE = re.compile(r"[A-Za-z]+")


def words_of(text: str) -> list[str]:
    """Alphabetic words, lowercased; hyphens split words."""
    return [w.lower() for w in _WORD_RE.findall(text)]


def skip_reason(query: str) -> str | None:
    """Why the typed query is not rewritten at all, or None."""
    mood = analyze_mood(query).mood.value
    if mood in SKIP_MOODS:
        return f"mood:{mood}"
    if is_credential_request(query) or is_imperative_credential_request(query):
        return "credential_request"
    return None


@dataclass
class ParaphraseSignal:
    """Independent offline support between two words (Dec 22 protocol, step 3)."""

    proposers: dict
    datamuse: dict
    surface: SubwordFold

    @classmethod
    def from_corpus_texts(cls, texts: list[str]) -> "ParaphraseSignal":
        from ops_copilot.datamuse_senses import load_table as load_datamuse

        table = load_datamuse().neighbours
        return cls(default_proposers(texts), table, SubwordFold(texts))

    def _surface(self, a: str, b: str) -> bool:
        for x, y in ((a, b), (b, a)):
            got = self.surface._one(x)
            if got and got[0] in (y, fold_token(y)):
                return True
        return False

    def _listed(self, a: str, b: str) -> bool:
        targets = {b, fold_token(b)}
        for key in {a, fold_token(a)}:
            for propose in self.proposers.values():
                if targets & set(propose(key)):
                    return True
            for row in self.datamuse.get(key) or ():
                if row[0] in targets:
                    return True
        return False

    def supports(self, a: str, b: str) -> bool:
        if a == b or fold_token(a) == fold_token(b):
            return True
        if self._surface(a, b):
            return True
        return self._listed(a, b) or self._listed(b, a)

    def paraphrase(self, slot: str, replacement: str) -> bool:
        a, b = words_of(slot), words_of(replacement)
        if not a or not b:
            return False
        return (all(any(self.supports(x, y) for y in b) for x in a)
                and all(any(self.supports(x, y) for x in a) for y in b))


class ParaphraseCheckedRewriter(WholeQueryRewriter):
    """Dec 21 rewriter whose candidate sets are cut to supported paraphrases, plus the skip."""

    def __init__(self, documents: Iterable) -> None:
        docs = list(documents)
        super().__init__(docs)
        self.signal = ParaphraseSignal.from_corpus_texts([d.title + " " + d.body for d in docs])
        self._supported_cache: dict[str, list[str]] = {}

    def supported_candidates(self, slot: str) -> list[str]:
        key = slot.lower()
        if key not in self._supported_cache:
            self._supported_cache[key] = [
                c for c in self.candidates if c != key and self.signal.paraphrase(slot, c)
            ]
        return list(self._supported_cache[key])

    def options(self, query: str, slots: list[Slot], mask) -> list[list[str]]:
        """Per slot: identity plus the TOP_K supported candidates by single-slot corpus score."""
        identity = tuple(s.text for s in slots)
        out: list[list[str]] = []
        for k, s in enumerate(slots):
            pool = self.supported_candidates(s.text)
            qs = [self._replace(query, slots, identity[:k] + (c,) + identity[k + 1:]) for c in pool]
            sc = self.score(qs, mask)
            order = sorted(range(len(pool)), key=lambda i: (-round(float(sc[i]), 6), pool[i]))
            out.append([s.text] + [pool[i] for i in order[:TOP_K]])
        return out

    def rewrite_checked(self, query: str, missing_terms: Iterable[str] = ()) -> tuple[RewriteResult, dict]:
        info: dict = {"skip": skip_reason(query), "supported": {}}
        slots = self.slots(query, missing_terms)
        if info["skip"] or not slots or len(slots) > MAX_SLOTS:
            return RewriteResult(query, tuple(s.text for s in slots)), info
        mask = self._unit_mask(self.anchors(query, slots))
        identity = tuple(s.text for s in slots)
        options = self.options(query, slots, mask)
        info["supported"] = {s.text: opts[1:] for s, opts in zip(slots, options)}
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
        ), info

    def rewrite(self, query: str, missing_terms: Iterable[str] = ()) -> RewriteResult:  # type: ignore[override]
        return self.rewrite_checked(query, missing_terms)[0]
