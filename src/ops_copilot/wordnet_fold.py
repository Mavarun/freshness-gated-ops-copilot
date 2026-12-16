"""WordNet synset paraphrase fold (Dec 16 protocol, ``wordnet_fold_protocol``).

A query rewrite that runs before every gate: a span the corpus does not know is replaced by the one corpus
word that shares its first WordNet sense (any part of speech). Multi-word WordNet lemmas (``set up``,
``carry out``) are spans too. The table (``data/wordnet/wn_synset_fold.json.gz``) is built mechanically by
``scripts/build_wordnet_fold.py`` from Princeton WordNet 3.0 and the corpus vocabulary; no eval file is read.

Table format: ``{"meta": {...}, "fold": {lemma: [[corpus_word, pos], ...]}, "exceptions": {inflected:
[base, ...]}}``. Only pairs that are mutual first senses (``MAX_SENSE_RANK``) are stored, so the runtime
rule is a lookup plus the uniqueness check.
"""

from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from ops_copilot.text import STOPWORDS, fold_token, tokenize
from ops_copilot.wordnet_fold_protocol import EXCLUDED, MAX_SENSE_RANK, MAX_SPAN

DEFAULT_TABLE = Path(__file__).resolve().parents[2] / "data" / "wordnet" / "wn_synset_fold.json.gz"
POS_FILES = {"n": "noun", "v": "verb", "a": "adj", "r": "adv"}
# WordNet morphy detachment rules (wnintro(7) / morphy(7)), per part of speech.
DETACH = {
    "n": (("s", ""), ("ses", "s"), ("xes", "x"), ("zes", "z"), ("ches", "ch"), ("shes", "sh"),
          ("men", "man"), ("ies", "y")),
    "v": (("s", ""), ("ies", "y"), ("es", "e"), ("es", ""), ("ed", "e"), ("ed", ""), ("ing", "e"),
          ("ing", "")),
    "a": (("er", ""), ("est", ""), ("er", "e"), ("est", "e")),
    "r": (),
}
_TOKEN_RE = re.compile(r"[A-Za-z0-9_'-]+")
_ADJ_MARKER = re.compile(r"\([a-z]+\)$")


# ---------------------------------------------------------------- WordNet parsing (builder side)

def parse_data(lines: Iterable[str]) -> dict[str, list[str]]:
    """``data.<pos>`` -> {synset offset: [lemma, ...]} (lower case, spaces for underscores)."""
    out: dict[str, list[str]] = {}
    for line in lines:
        if line.startswith("  ") or not line.strip():
            continue
        parts = line.split()
        n = int(parts[3], 16)
        words = parts[4:4 + 2 * n:2]
        out[parts[0]] = [_ADJ_MARKER.sub("", w).replace("_", " ").lower() for w in words]
    return out


def parse_index(lines: Iterable[str]) -> dict[str, list[str]]:
    """``index.<pos>`` -> {lemma: [synset offset, ...]} in WordNet's sense order (most frequent first)."""
    out: dict[str, list[str]] = {}
    for line in lines:
        if line.startswith("  ") or not line.strip():
            continue
        parts = line.split()
        n_syn, n_ptr = int(parts[2]), int(parts[3])
        offsets = parts[4 + n_ptr + 2:]
        assert len(offsets) == n_syn, line
        out[parts[0].replace("_", " ").lower()] = offsets
    return out


def parse_exceptions(lines: Iterable[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for line in lines:
        parts = line.split()
        if len(parts) >= 2:
            out[parts[0].replace("_", " ")] = [p.replace("_", " ") for p in parts[1:]]
    return out


def build_table(data: dict[str, dict[str, list[str]]], index: dict[str, dict[str, list[str]]],
                exceptions: dict[str, dict[str, list[str]]], targets: Iterable[str],
                max_rank: int = MAX_SENSE_RANK) -> dict:
    """Mutual first-sense pairs ``lemma -> corpus word`` over every part of speech."""
    targets = {t for t in targets if t not in EXCLUDED}
    fold: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for pos in POS_FILES:
        idx, syn = index[pos], data[pos]
        for target in targets:
            for offset in idx.get(target, [])[:max_rank]:
                for lemma in syn[offset]:
                    if lemma == target or lemma in EXCLUDED or any(w in EXCLUDED for w in lemma.split()):
                        continue
                    if offset in idx.get(lemma, [])[:max_rank]:
                        fold[lemma].add((target, pos))
    keys = set(fold)
    exc = {}
    for pos in POS_FILES:
        for inflected, bases in exceptions[pos].items():
            kept = [b for b in bases if b in keys]
            if kept and inflected not in EXCLUDED:
                exc.setdefault(inflected, [])
                exc[inflected] += [b for b in kept if b not in exc[inflected]]
    return {"fold": {k: sorted([list(p) for p in v]) for k, v in sorted(fold.items())},
            "exceptions": dict(sorted(exc.items()))}


def dump_table(table: dict, meta: dict, path: Path) -> None:
    payload = {"meta": meta, **table}
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True, separators=(",", ":"))


def load_table(path: Path = DEFAULT_TABLE) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- runtime fold

@dataclass(frozen=True)
class FoldResult:
    text: str
    mappings: tuple[tuple[str, str], ...] = field(default_factory=tuple)


class WordNetFold:
    """Rewrite unknown spans to their unique mutual-first-sense corpus word."""

    def __init__(self, corpus_texts: Iterable[str], table: dict | None = None) -> None:
        tab = table or load_table()
        self.fold = {k: [tuple(p) for p in v] for k, v in tab["fold"].items()}
        self.exceptions = tab["exceptions"]
        texts = list(corpus_texts)
        self.vocab = set()
        for t in texts:
            for tok in tokenize(t):
                self.vocab.add(tok)
                self.vocab.add(fold_token(tok))
        self.corpus_lower = " ".join(" ".join(t.lower().split()) for t in texts)

    def known(self, word: str) -> bool:
        return word in self.vocab or fold_token(word) in self.vocab

    def bases(self, word: str) -> list[str]:
        """The word itself, its exception-list bases, then morphy detachments that are table keys."""
        out = [word] + list(self.exceptions.get(word, []))
        for rules in DETACH.values():
            for suffix, repl in rules:
                if word.endswith(suffix) and len(word) > len(suffix) + 1:
                    out.append(word[: len(word) - len(suffix)] + repl)
        seen, keep = set(), []
        for b in out:
            if b in self.fold and b not in seen:
                seen.add(b)
                keep.append(b)
        return keep

    def targets(self, keys: list[str]) -> set[str]:
        return {t for k in keys for t, _pos in self.fold.get(k, [])}

    def _span_keys(self, words: list[str]) -> list[str]:
        if len(words) == 1:
            w = words[0]
            if w in STOPWORDS or self.known(w):
                return []
            return self.bases(w)
        phrase = " ".join(words)
        if phrase in self.corpus_lower:
            return []
        keys = [phrase] if phrase in self.fold else []
        first, rest = words[0], " ".join(words[1:])
        for b in self.bases_any(first):
            cand = f"{b} {rest}"
            if cand in self.fold and cand not in keys:
                keys.append(cand)
        return keys

    def bases_any(self, word: str) -> list[str]:
        out = list(self.exceptions.get(word, []))
        for rules in DETACH.values():
            for suffix, repl in rules:
                if word.endswith(suffix) and len(word) > len(suffix) + 1:
                    out.append(word[: len(word) - len(suffix)] + repl)
        return out

    def apply(self, query: str) -> FoldResult:
        toks = list(_TOKEN_RE.finditer(query))
        pieces, mappings, cursor, i = [], [], 0, 0
        while i < len(toks):
            done = False
            for n in range(min(MAX_SPAN, len(toks) - i), 0, -1):
                span = toks[i:i + n]
                words = [m.group(0).lower() for m in span]
                if any(any(ch.isdigit() or ch == "_" for ch in w) or w in EXCLUDED for w in words):
                    continue
                if n > 1 and any(query[span[j].end():span[j + 1].start()] != " " for j in range(n - 1)):
                    continue
                keys = self._span_keys(words)
                found = self.targets(keys)
                if len(found) == 1:
                    target = next(iter(found))
                    pieces.append(query[cursor:span[0].start()])
                    pieces.append(target)
                    cursor = span[-1].end()
                    mappings.append((" ".join(words), target))
                    i += n
                    done = True
                    break
            if not done:
                i += 1
        pieces.append(query[cursor:])
        return FoldResult("".join(pieces), tuple(mappings))
