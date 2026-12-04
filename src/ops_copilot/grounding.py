"""Lexical grounding: IDF-weighted coverage plus a high-IDF key-token gate.

Salience policy (which query words evidence must support):

- stopwords and politeness/discourse filler (``text.NON_SALIENT``) are never
  salient, so "Hey team, sorry to bother you" cannot outweigh the question;
- identifiers and numbers (``text.is_identifier``) are salient and exact-only;
- corpus-known content words are salient with their corpus IDF;
- any other unknown word stays salient with the high OOV weight. That is
  deliberate: "millicore", "chargeback", or "SAP" are unknown *content*, and
  counting them as missing is what keeps the ungrounded / no-evidence traps
  refusing. Only filler is exempt, never unfamiliar content.

Typo tolerance: an unknown, non-identifier word that is one edit away from a
unique corpus word (``lexicon.CorpusVocabulary.correct``) is matched as that
word ("checkuot" -> "checkout"); if it is one edit from a stopword/filler
("whhat", "crrent") it is dropped as filler. Identifiers stay exact-only.

Synonym awareness: a query word is also supported by any member of its
corpus-side equivalence group (``synonyms.OPS_EQUIVALENTS``; "usage" is
supported by "utilization"), and hyphen spellings are interchangeable ("oncall" ~
"on-call"). An unknown word whose group has a corpus-known member is weighted
like that member instead of as OOV. The eval's own perturbation map is never
consulted (see synonyms.py for the leakage note).

Tag-synonym backoff (optional, ``tag_synonyms.TagSynonymBackoff``): a word that
is still unknown after the synonym and typo steps may be supported by corpus
words that a Stack Exchange site's community made a tag synonym of it (an
external ops-domain resource), weighted like the heaviest of them. With
``tagsyn_known`` a known word's tag substitutes are also accepted as support.
It runs before the word-vector backoff.

Wiktionary backoff (optional, ``wiktionary_senses.WiktionarySenseBackoff``):
the same, with corpus words that a computing-labelled Wiktionary sense of the
word lists as a synonym or names in its gloss. It runs after the tag synonyms.

Word-vector backoff (optional, ``word_vectors.WordVectorBackoff``): a word that
is still unknown after the synonym and typo steps may be supported by its
counter-fitted substitutes among the corpus words (an external PPDB/WordNet-
constrained resource, cosine >= a dev-calibrated threshold), weighted like the
heaviest of them. With ``wordvec_known`` a known word's substitutes are also
accepted as support. It runs before the corpus PPMI backoff.

Semantic backoff (optional, ``semantic.SemanticBackoff``): a word that is still
unknown after the synonym and typo steps may be supported by its closest
corpus words from the corpus PPMI/SVD embedding (or one char-trigram
neighbour), weighted like the heaviest of them. It is the last step, so it never
changes known words, identifiers, synonyms, or typo snaps.

Gloss-sense backoff (optional, ``gloss_sense.GlossSenseBackoff``): a word that
is still unknown after the synonym and typo steps may be supported by corpus
words reachable through a definitional bridge over Wiktionary computing *verb*
senses (full gloss content, not gloss heads alone). It runs after Wiktionary
heads and before the word-vector backoff. Verb grounding stays off by default.

Noun gloss-sense backoff (optional, ``noun_gloss_sense.NounGlossSenseBackoff``):
the same idea over *all* POS plus an ops-noun seed, gated by a high
sense-pair gloss cosine. With ``noun_gloss_known`` a known word's noun-sense
substitutes are also accepted as support (lag supported by latency). It runs
after gloss-sense and before the word-vector backoff.

Answer-support model (optional, ``qa_translation.AnswerSupportModel``): unlike
the backoffs above it looks at the *evidence*. A salient plain word the
evidence does not contain may count as supported when some evidence word
answers it under a question <- answer translation model trained on outside
Stack Exchange data (lift ``log T(q|a) / P(q)`` >= a dev-calibrated
threshold). It applies to unknown words and, with ``answer_known``, to known
corpus words used in another sense. At most ``answer_max_terms`` words are
rescued per evidence text; in strict mode (default) every missing salient
word must be rescued (no other gap) and only wh-questions qualify, the same
rules as the embedding rescue below.

Semantic grounding (optional, ``EmbeddingSupport``, sentence embeddings): a
salient term that is still *unknown* after all of the above (not a corpus word,
not an identifier or number, alphabetic) may count as supported by a chunk when
some sentence of that chunk has cosine >= ``threshold`` with the rewritten
query. The threshold is calibrated on the clean golden set plus the *dev*
synonym rows only (``scripts/calibrate_semantic_grounding.py``). It is a
backoff alongside the lexical checks, not a replacement: at most
``max_rescued_terms`` unknown words can be rescued per query, the answer
coverage check stays lexical, and in strict mode (default) the rescue only
applies when *every other* salient term of the query is matched lexically by
that evidence, and only for wh-questions. Strict mode exists because the
non-strict version answered the ``g19-synonym`` trap (*rollback steps*): the
flag page is topically close to the query, so ``steps`` was rescued while the
known word ``rollback`` was simply absent. The wh-question rule keeps an
unrecognised command (*Can you reboot payments-worker?*) off the read path.
"""

from __future__ import annotations

from collections import OrderedDict

import math
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

from ops_copilot.embeddings import EmbeddingBackend, evidence_sentences

from ops_copilot.passage_support import (
    NULL_SEED,
    PassageSupportModel,
    control_pool,
    control_words,
    credited_word_problems,
    null_percentile,
    pool_null_percentile,
)
from ops_copilot.qa_translation import AnswerSupportModel, Translation
from ops_copilot.qa_translation import words as qa_words
from ops_copilot.lexicon import WH_WORDS, CorpusVocabulary, fix_interrogative_typos
from ops_copilot.semantic import SemanticBackoff
from ops_copilot.synonyms import equivalents, fold_phrases, hyphen_variants
from ops_copilot.text import (
    NON_SALIENT,
    content_tokens,
    fold_token,
    idf_map,
    is_identifier,
    match_tokens,
    normalize_text,
    stem_forms,
)
from ops_copilot.types import Chunk, GroundingResult
from ops_copilot.tag_synonyms import TagSynonymBackoff
from ops_copilot.wiktionary_senses import WiktionarySenseBackoff
from ops_copilot.gloss_sense import GlossSenseBackoff
from ops_copilot.noun_gloss_sense import NounGlossSenseBackoff
from ops_copilot.word_vectors import NeighbourTable, WordVectorBackoff


@dataclass(frozen=True)
class QueryTerm:
    """One salient query term and the evidence forms that count as support."""

    token: str
    kind: str  # identifier | known | typo | synonym | wordvec | semantic | unknown
    weight: float
    alts: frozenset[str]

    def supported_by(self, evidence_forms: set[str]) -> bool:
        return any(a in evidence_forms for a in self.alts)


class EmbeddingSupport:
    """Max cosine between the (rewritten) query and any evidence sentence."""

    def __init__(
        self,
        backend: EmbeddingBackend,
        threshold: float,
        *,
        query_form: Callable[[str], str] | None = None,
        max_rescued_terms: int = 1,
        strict: bool = True,
    ) -> None:
        self.backend = backend
        self.strict = bool(strict)
        self.threshold = float(threshold)
        self.query_form = query_form or normalize_text
        self.max_rescued_terms = int(max_rescued_terms)
        self._qcache: dict[str, np.ndarray | None] = {}

    def query_vector(self, query: str) -> np.ndarray | None:
        if query not in self._qcache:
            self._qcache[query] = self.backend.vector(self.query_form(query))
        return self._qcache[query]

    def best_similarity(self, query: str, evidence_parts: Sequence[str]) -> float | None:
        """Highest query-sentence cosine, or ``None`` when nothing is embeddable."""
        qv = self.query_vector(query)
        if qv is None:
            return None
        sentences = [s for part in evidence_parts for s in evidence_sentences(part)]
        vecs = [v for v in self.backend.lookup(sentences) if v is not None]
        if not vecs:
            return None
        return float(np.max(np.vstack(vecs) @ qv))

    def supports(self, query: str, evidence_parts: Sequence[str]) -> bool:
        best = self.best_similarity(query, evidence_parts)
        return best is not None and best >= self.threshold


@dataclass(frozen=True)
class Support:
    """Which salient terms an evidence text supports, lexically or semantically."""

    terms: list[QueryTerm]
    lexical: frozenset[str]
    rescued: frozenset[str]
    similarity: float | None
    translated: tuple[Translation, ...] = ()
    passage: tuple[Translation, ...] = ()
    passage_prob: float | None = None

    @property
    def translated_tokens(self) -> frozenset[str]:
        return frozenset(t.query_word for t in self.translated)

    @property
    def passage_tokens(self) -> frozenset[str]:
        return frozenset(t.query_word for t in self.passage)

    def ok(self, term: QueryTerm) -> bool:
        return (
            term.token in self.lexical
            or term.token in self.rescued
            or term.token in self.translated_tokens
            or term.token in self.passage_tokens
        )


NONKEY_RULES = ("off", "all", "corpus", "idf")
# Term kinds that are the corpus's own words (not a substitute found for an outside word).
CORPUS_KINDS = frozenset({"known", "typo", "identifier"})
# Evidence-side compound parts the non-key rule may credit (off by default):
# "hyphen" splits "checkout-primary" into checkout/primary; "joined" also splits
# underscores ("checkout_retry"). Only plain alphabetic parts of >= 3 letters count.
NONKEY_PARTS = ("off", "hyphen", "joined")


def evidence_part_forms(evidence: str, mode: str) -> frozenset[str]:
    """Plain-word parts of the evidence's compound tokens, with plural variants.

    ``mode`` is one of ``NONKEY_PARTS``. Parts with a digit or under three letters
    (``p99``, ``us`` in ``us-east-1``) are dropped: they are identifier fragments,
    not words a question would use on their own.
    """
    if mode == "off":
        return frozenset()
    seps = "-" if mode == "hyphen" else "-_"
    parts: list[str] = []
    for tok in content_tokens(evidence):
        if not any(ch in tok for ch in seps):
            continue
        piece = tok
        for ch in seps[1:]:
            piece = piece.replace(ch, seps[0])
        parts.extend(x for x in piece.split(seps[0]) if len(x) >= 3 and x.isalpha())
    return frozenset(match_tokens(parts))


def _quantile(values: list[float], q: float) -> float:
    """Lower empirical quantile of sorted ``values`` (0.0 when empty)."""
    if not values:
        return 0.0
    q = min(max(q, 0.0), 1.0)
    return values[min(int(q * len(values)), len(values) - 1)]


class Grounder:
    """Mark an answer ungrounded when the query is not supported by evidence."""

    def __init__(
        self,
        corpus_texts: list[str],
        threshold: float = 0.52,
        *,
        typo_tolerance: bool = True,
        synonyms: bool = True,
        semantic: SemanticBackoff | None = None,
        embed_support: EmbeddingSupport | None = None,
        wordvec: WordVectorBackoff | None = None,
        wordvec_known: bool = False,
        tagsyn: TagSynonymBackoff | None = None,
        tagsyn_known: bool = False,
        wiktionary: WiktionarySenseBackoff | None = None,
        wiktionary_known: bool = False,
        answer_support: AnswerSupportModel | None = None,
        answer_known: bool = False,
        answer_max_terms: int = 1,
        answer_strict: bool = True,
        passage_support: PassageSupportModel | None = None,
        passage_min_prob: float = 0.5,
        passage_known: bool = True,
        passage_max_terms: int = 1,
        passage_strict: bool = True,
        passage_sense: NeighbourTable | None = None,
        passage_sense_known_only: bool = False,
        passage_null_min: float = 0.0,
        passage_null_controls: int = 100,
        passage_null_seed: int = NULL_SEED,
        passage_null_sticky: bool = False,
        passage_null_pool: bool = False,
        passage_credit_stop: bool = False,
        passage_credit_top_freq: int = 0,
        passage_credit_max_rank: int = 0,
        gloss_sense: GlossSenseBackoff | None = None,
        noun_gloss: NounGlossSenseBackoff | None = None,
        noun_gloss_known: bool = False,
        nonkey_rule: str = "off",
        nonkey_idf_quantile: float = 0.5,
        nonkey_parts: str = "off",
        stem: bool = False,
    ) -> None:
        tokenized = [content_tokens(text) for text in corpus_texts]
        self.idf = idf_map(tokenized)
        if nonkey_rule not in NONKEY_RULES:
            raise ValueError(f"nonkey_rule must be one of {NONKEY_RULES}, got {nonkey_rule!r}")
        # Non-key coverage rule (off by default; see nonkey_unsupported).
        self.nonkey_rule = nonkey_rule
        if nonkey_parts not in NONKEY_PARTS:
            raise ValueError(f"nonkey_parts must be one of {NONKEY_PARTS}, got {nonkey_parts!r}")
        self.nonkey_parts = nonkey_parts
        # Stem-aware support (Dec 4, off; stem_grounding_protocol.py): every term and every
        # evidence form also carries its light stem, so "rotated" is supported by "Rotate".
        self.stem = bool(stem)
        self.nonkey_min_idf = _quantile(sorted(self.idf.values()), float(nonkey_idf_quantile))
        self.n_docs = max(len(tokenized), 1)
        self.oov_idf = math.log(self.n_docs + 1.0) + 1.0
        self.threshold = threshold
        self.typo_tolerance = typo_tolerance
        self.synonyms = synonyms
        self.semantic = semantic
        self.embed_support = embed_support
        self.wordvec = wordvec
        self.wordvec_known = bool(wordvec_known and wordvec is not None)
        self.tagsyn = tagsyn
        self.tagsyn_known = bool(tagsyn_known and tagsyn is not None)
        self.wiktionary = wiktionary
        self.wiktionary_known = bool(wiktionary_known and wiktionary is not None)
        self.vocab = CorpusVocabulary(tokenized, extra_words=NON_SALIENT)
        self.answer_support = answer_support
        self.answer_known = bool(answer_known)
        self.answer_max_terms = int(answer_max_terms)
        self.answer_strict = bool(answer_strict)
        self.passage_support = passage_support
        self.passage_min_prob = float(passage_min_prob)
        self.passage_known = bool(passage_known)
        self.passage_max_terms = int(passage_max_terms)
        self.passage_strict = bool(passage_strict)
        self.passage_sense = passage_sense
        # Apply the word-meaning check to known corpus words only (unknown words skip it).
        self.passage_sense_known_only = bool(passage_sense_known_only)
        self.passage_null_min = float(passage_null_min)
        self.passage_null_controls: tuple[str, ...] = ()
        self.passage_null_sticky = bool(passage_null_sticky)
        # query -> words the null test vetoed on some evidence part (sticky mode)
        self._null_vetoed: OrderedDict[str, frozenset[str]] = OrderedDict()
        self.passage_null_pool = bool(passage_null_pool)
        # (query, word, percentile) of every null test run, newest last (bounded);
        # read by the report-only diagnostics, never by a decision.
        self.null_log: list[tuple[str, str, float]] = []
        # Credited-word check (off): a generic passage word may not vouch.
        self.passage_credit_stop = bool(passage_credit_stop)
        self.passage_credit_top_freq = int(passage_credit_top_freq)
        self.passage_credit_max_rank = int(passage_credit_max_rank)
        # (query, word, credited, problems) of every credited-word check that vetoed (bounded).
        self.credit_log: list[tuple[str, str, str, tuple[str, ...]]] = []
        if passage_support is not None and self.passage_null_min > 0:
            corpus_qa = {w for text in corpus_texts for w in qa_words(text)}
            exclude = corpus_qa | set(self.idf)
            if self.passage_null_pool:  # seed-free: the whole pool, no sample
                self.passage_null_controls = control_pool(passage_support.vectors, exclude)
            else:
                self.passage_null_controls = control_words(
                    passage_support.vectors, exclude, k=int(passage_null_controls),
                    seed=int(passage_null_seed),
                )
        self.gloss_sense = gloss_sense
        self.noun_gloss = noun_gloss
        self.noun_gloss_known = bool(noun_gloss_known and noun_gloss is not None)

    def _weight(self, token: str) -> float:
        return self.idf.get(token, self.oov_idf)

    def _alts(self, tok: str) -> frozenset[str]:
        alts = {tok}
        if self.synonyms:
            alts |= hyphen_variants(tok)
            if not is_identifier(tok):
                alts |= equivalents(tok)
        return frozenset(alts)

    def _term(self, tok: str) -> QueryTerm | None:
        """Classify one content token; with ``stem`` on, its alternatives also carry their stems."""
        term = self._term_plain(tok)
        if term is None or not self.stem or term.kind == "identifier":
            return term
        return QueryTerm(term.token, term.kind, term.weight, term.alts | frozenset(stem_forms(term.alts)))

    def _term_plain(self, tok: str) -> QueryTerm | None:
        """Classify one content token; ``None`` means non-salient (typo'd filler)."""
        if is_identifier(tok):
            return QueryTerm(tok, "identifier", self._weight(tok), self._alts(tok))
        if tok in self.idf:
            alts = self._alts(tok)
            if self.tagsyn_known:
                alts = alts | self._tagsyn_near(tok)
            if self.wiktionary_known:
                alts = alts | self._wiktionary_near(tok)
            if self.noun_gloss_known:
                alts = alts | self._noun_gloss_near(tok)
            if self.wordvec_known:
                alts = alts | self._wordvec_near(tok)
            return QueryTerm(tok, "known", self._weight(tok), alts)
        if self.synonyms:
            known = [w for w in equivalents(tok) if w in self.idf]
            if known:
                weight = max(self._weight(w) for w in known)
                return QueryTerm(tok, "synonym", weight, self._alts(tok))
        if self.typo_tolerance:
            fixed = self.vocab.correct(tok)
            if self.vocab.is_typo_of_any(tok, NON_SALIENT):
                return None
            if fixed is not None and fixed in self.idf:
                return QueryTerm(fixed, "typo", self._weight(fixed), self._alts(fixed))
        if self.tagsyn is not None and not is_identifier(tok):
            ts = self._tagsyn_near(tok)
            if ts:
                weight = max(self._weight(w) for w in ts)
                return QueryTerm(tok, "tagsyn", weight, frozenset({tok, *ts}))
        if self.wiktionary is not None and not is_identifier(tok):
            wk = self._wiktionary_near(tok)
            if wk:
                weight = max(self._weight(w) for w in wk)
                return QueryTerm(tok, "wiktionary", weight, frozenset({tok, *wk}))
        if self.gloss_sense is not None and not is_identifier(tok):
            gs = self._gloss_sense_near(tok)
            if gs:
                weight = max(self._weight(w) for w in gs)
                return QueryTerm(tok, "gloss_sense", weight, frozenset({tok, *gs}))
        if self.noun_gloss is not None and not is_identifier(tok):
            ng = self._noun_gloss_near(tok)
            if ng:
                weight = max(self._weight(w) for w in ng)
                kind = getattr(self.noun_gloss, "term_kind", "noun_gloss_sense")
                return QueryTerm(tok, kind, weight, frozenset({tok, *ng}))
        if self.wordvec is not None and not is_identifier(tok):
            wv = self._wordvec_near(tok)
            if wv:
                weight = max(self._weight(w) for w in wv)
                return QueryTerm(tok, "wordvec", weight, frozenset({tok, *wv}))
        if self.semantic is not None and not is_identifier(tok):
            near = [n.word for n in self.semantic.neighbours(tok) if n.word in self.idf]
            if near:
                weight = max(self._weight(w) for w in near)
                return QueryTerm(tok, "semantic", weight, frozenset({tok, *near}))
        return QueryTerm(tok, "unknown", self.oov_idf, frozenset({tok}))

    def _tagsyn_near(self, tok: str) -> frozenset[str]:
        """Tag-synonym substitutes of ``tok`` that are corpus words."""
        if self.tagsyn is None:
            return frozenset()
        return frozenset(n.word for n in self.tagsyn.neighbours(tok) if n.word in self.idf)

    def _wiktionary_near(self, tok: str) -> frozenset[str]:
        """Wiktionary computing-sense substitutes of ``tok`` that are corpus words."""
        if self.wiktionary is None:
            return frozenset()
        return frozenset(n.word for n in self.wiktionary.neighbours(tok) if n.word in self.idf)

    def _gloss_sense_near(self, tok: str) -> frozenset[str]:
        """Definitional-bridge substitutes of ``tok`` that are corpus words."""
        if self.gloss_sense is None:
            return frozenset()
        return frozenset(n.word for n in self.gloss_sense.neighbours(tok) if n.word in self.idf)

    def _noun_gloss_near(self, tok: str) -> frozenset[str]:
        """Noun-sense definitional substitutes of ``tok`` that are corpus words."""
        if self.noun_gloss is None:
            return frozenset()
        return frozenset(n.word for n in self.noun_gloss.neighbours(tok) if n.word in self.idf)

    def _wordvec_near(self, tok: str) -> frozenset[str]:
        """Counter-fitted substitutes of ``tok`` that are corpus words."""
        if self.wordvec is None:
            return frozenset()
        return frozenset(n.word for n in self.wordvec.neighbours(tok) if n.word in self.idf)

    def _query_tokens(self, query: str) -> list[str]:
        text = normalize_text(query)
        if self.typo_tolerance:
            text = fix_interrogative_typos(text, self.vocab)
        if self.synonyms:
            text = fold_phrases(text)
        return content_tokens(text)

    def _evidence_forms(self, evidence: str) -> set[str]:
        forms = match_tokens(content_tokens(evidence))
        if self.synonyms:
            forms |= {v for tok in list(forms) for v in hyphen_variants(tok)}
        if self.stem:
            forms |= stem_forms(list(forms))
        return forms

    def terms(self, query: str) -> list[QueryTerm]:
        """Unique salient terms of ``query`` in first-seen order."""
        lone = bool(getattr(self.noun_gloss, "lone_unknown", False))
        contextual = hasattr(self.noun_gloss, "set_context")
        toks = self._query_tokens(query)
        if contextual:
            # Corpus words of this query, for context-gated noun backoffs.
            self.noun_gloss.set_context(frozenset(t for t in toks if t in self.idf))
        try:
            if lone:
                self.noun_gloss.set_suspend_unknown(True)
            try:
                seen: set[str] = set()
                out: list[QueryTerm] = []
                for tok in toks:
                    term = self._term(tok)
                    if term is None or term.token in seen:
                        continue
                    seen.add(term.token)
                    out.append(term)
            finally:
                if lone:
                    self.noun_gloss.set_suspend_unknown(False)
            if lone:
                unknown = [i for i, t in enumerate(out) if t.kind == "unknown"]
                if len(unknown) == 1:
                    # The single unknown content word may take a noun-sense substitute.
                    redo = self._term(out[unknown[0]].token)
                    if redo is not None:
                        out[unknown[0]] = redo
        finally:
            if contextual:
                self.noun_gloss.set_context(None)
        return out

    def _unique(self, text: str) -> list[str]:
        return [t.token for t in self.terms(text)]

    def _key_terms(self, terms: list[QueryTerm], k: int | None = None) -> list[QueryTerm]:
        ranked = sorted(terms, key=lambda t: t.weight, reverse=True)
        if k is None:
            k = max(1, math.ceil(len(ranked) / 2.0))
        return ranked[: min(k, len(ranked))]

    def key_tokens(self, query: str, k: int | None = None) -> list[str]:
        return [t.token for t in self._key_terms(self.terms(query), k)]

    def is_wh_question(self, query: str) -> bool:
        text = normalize_text(query)
        if self.typo_tolerance:
            text = fix_interrogative_typos(text, self.vocab)
        return any(w in WH_WORDS for w in text.split())

    @staticmethod
    def rescuable(term: QueryTerm) -> bool:
        """Only still-unknown plain words may be supported by embeddings."""
        return term.kind == "unknown" and term.token.isalpha() and not is_identifier(term.token)

    def translatable(self, term: QueryTerm) -> bool:
        """Plain words the answer-support model may vouch for (scope-dependent)."""
        if not term.token.isalpha() or is_identifier(term.token):
            return False
        if term.kind == "known":
            return self.answer_known
        return term.kind not in ("identifier",)

    def translation_support(
        self, query: str, terms: list[QueryTerm], lexical: frozenset[str], evidence: str
    ) -> tuple[Translation, ...]:
        """Missing words that some evidence word answers (all-or-nothing per evidence)."""
        model = self.answer_support
        if model is None:
            return ()
        missing = [t for t in terms if t.token not in lexical]
        if not missing:
            return ()
        cands = [t for t in missing if self.translatable(t)]
        if not cands:
            return ()
        if self.answer_strict and (len(cands) != len(missing) or not self.is_wh_question(query)):
            return ()
        ev_words = set(qa_words(evidence))
        found: list[Translation] = []
        for t in cands:
            tr = model.supports(t.token, ev_words)
            if tr is not None:
                # keep the term's own token so ``Support.ok`` can match it
                found.append(Translation(t.token, tr.evidence_word, tr.score))
        if self.answer_strict and len(found) != len(cands):
            return ()
        if not found or len(found) > self.answer_max_terms:
            return ()
        return tuple(found)

    def passage_eligible(self, term: QueryTerm) -> bool:
        """Plain words the passage classifier may vouch for (scope-dependent)."""
        if not term.token.isalpha() or is_identifier(term.token):
            return False
        if term.kind == "known":
            return self.passage_known
        return term.kind != "identifier"

    def _plain_weight(self, word: str) -> float:
        return self.idf.get(word, self.idf.get(word + "s", self.oov_idf))

    def passage_sense_ok(self, query_word: str, evidence_word: str) -> bool:
        """True if the counter-fitted table lists ``evidence_word`` as a substitute.

        The table keeps each word's 5 nearest corpus words with cosine >= 0.50;
        a pair outside it (or a word outside the vectors) fails closed.
        """
        table = self.passage_sense
        if table is None:
            return True
        q = query_word.lower()
        targets = {fold_token(evidence_word), evidence_word}
        for key in dict.fromkeys((q, fold_token(q))):
            if any(w in targets or fold_token(w) in targets for w, _s in table.get(key)):
                return True
        return False

    @property
    def credit_check_on(self) -> bool:
        return bool(self.passage_credit_stop or self.passage_credit_top_freq or self.passage_credit_max_rank)

    def _remember_null_veto(self, query: str, word: str) -> None:
        self._null_vetoed[query] = self._null_vetoed.get(query, frozenset()) | {word}
        self._null_vetoed.move_to_end(query)
        while len(self._null_vetoed) > 512:
            self._null_vetoed.popitem(last=False)

    def passage_rescue(
        self,
        query: str,
        terms: list[QueryTerm],
        covered: frozenset[str],
        evidence_parts: Sequence[str],
    ) -> tuple[tuple[Translation, ...], float | None]:
        """Missing words vouched for by the passage classifier, and its probability.

        Strict mode: wh-questions only, every missing term must be an eligible
        plain word, at most ``passage_max_terms`` of them. The classifier reads
        the plain words of the whole query against each evidence part and the
        best part decides (all-or-nothing).
        """
        model = self.passage_support
        if model is None:
            return (), None
        missing = [t for t in terms if t.token not in covered]
        if not missing:
            return (), None
        cands = [t for t in missing if self.passage_eligible(t)]
        if not cands or len(cands) > self.passage_max_terms:
            return (), None
        if self.passage_strict and (len(cands) != len(missing) or not self.is_wh_question(query)):
            return (), None
        q_words = [fold_token(t.token) for t in terms if t.token.isalpha() and not is_identifier(t.token)]
        best = None
        best_words: list[str] = []
        for part in evidence_parts:
            p_words = qa_words(part)
            v = model.verdict(q_words, p_words, self._plain_weight)
            if v is not None and (best is None or v.prob > best.prob):
                best, best_words = v, p_words
        if best is None:
            return (), None
        if best.prob < self.passage_min_prob:
            return (), best.prob
        # The classifier scores the whole question against the passage; a high
        # P with zero credit for a missing word (no domain-vector neighbour)
        # must not rescue that word — otherwise "wellness" is vouched for by
        # Redis/checkout-pool alone.
        out = []
        for t in cands:
            word, sim = best.best.get(fold_token(t.token), (None, 0.0))
            if word is None:
                return (), best.prob
            # Word-meaning check (off by default): the domain vectors credit
            # topical neighbours ("colour" <- "default"), so the counter-fitted
            # table must also list the credited word as a substitute.
            # Known-only mode (off): a corpus word the evidence lacks names its own
            # topic, so only it needs a listed substitute ("max" <- "rate" fails).
            sense_applies = not self.passage_sense_known_only or t.kind == "known"
            if self.passage_sense is not None and sense_applies and not self.passage_sense_ok(t.token, word):
                return (), best.prob
            # Null-control test (off by default): the passage must prefer this
            # word to most unrelated words, or the probability came from the
            # topic alone ("What flavour is the checkout_retry flag?").
            # Credited-word check (off by default): a stop word, a very frequent
            # word or a non-mutual neighbour may not vouch ("taste" <- "one").
            # The veto shares the null test's sticky memory, so a later
            # evidence part cannot rescue the same word for the same query.
            if self.credit_check_on:
                key = fold_token(t.token)
                if self.passage_null_sticky and key in self._null_vetoed.get(query, frozenset()):
                    return (), best.prob
                probs = credited_word_problems(
                    model.vectors, key, word, stop=self.passage_credit_stop,
                    top_freq=self.passage_credit_top_freq, max_rank=self.passage_credit_max_rank,
                )
                if probs:
                    self.credit_log.append((query, key, word, probs))
                    del self.credit_log[:-4096]
                    if self.passage_null_sticky:
                        self._remember_null_veto(query, key)
                    return (), best.prob
            if self.passage_null_min > 0 and self.passage_null_controls:
                key = fold_token(t.token)
                if self.passage_null_sticky and key in self._null_vetoed.get(query, frozenset()):
                    return (), best.prob
                pct = (pool_null_percentile if self.passage_null_pool else null_percentile)(
                    model, q_words, fold_token(t.token), best_words, self._plain_weight,
                    self.passage_null_controls,
                )
                self.null_log.append((query, key, pct))
                del self.null_log[:-4096]
                if pct < self.passage_null_min:
                    if self.passage_null_sticky:
                        self._remember_null_veto(query, key)
                    return (), best.prob
            out.append(Translation(t.token, word, round(float(sim), 4)))
        return tuple(out), best.prob

    def support(
        self,
        query: str,
        evidence: str,
        *,
        evidence_parts: Sequence[str] | None = None,
        semantic: bool = True,
    ) -> Support:
        """Lexical support per term, plus the semantic rescue when enabled."""
        terms = self.terms(query)
        ev = self._evidence_forms(evidence)
        lexical = frozenset(t.token for t in terms if t.supported_by(ev))
        rescued: frozenset[str] = frozenset()
        sim: float | None = None
        translated = (
            self.translation_support(query, terms, lexical, evidence) if semantic else ()
        )
        if translated:
            lexical_plus = lexical | frozenset(t.query_word for t in translated)
        else:
            lexical_plus = lexical
        passage: tuple[Translation, ...] = ()
        passage_prob: float | None = None
        if semantic and self.passage_support is not None:
            passage, passage_prob = self.passage_rescue(
                query, terms, lexical_plus, evidence_parts or [evidence]
            )
            lexical_plus = lexical_plus | frozenset(t.query_word for t in passage)
        es = self.embed_support if semantic else None
        if es is not None and terms:
            missing = [t for t in terms if t.token not in lexical_plus]
            candidates = [t for t in missing if self.rescuable(t)]
            # Strict mode: every other salient term must be matched lexically,
            # so a topical sentence cannot paper over a missing known word.
            complete = len(candidates) == len(missing) or not es.strict
            # Strict mode: only wh-questions (what / how / who ...) get a
            # semantic rescue. "Can you reboot X?" names an action the write
            # gate did not recognise; it must never become a read-path answer.
            question = not es.strict or self.is_wh_question(query)
            if candidates and complete and question and len(candidates) <= es.max_rescued_terms:
                sim = es.best_similarity(query, evidence_parts or [evidence])
                if sim is not None and sim >= es.threshold:
                    rescued = frozenset(t.token for t in candidates)
        return Support(terms, lexical, rescued, sim, translated, passage, passage_prob)

    def keys_supported(
        self, query: str, evidence: str, *, evidence_parts: Sequence[str] | None = None
    ) -> bool:
        """Every term in the high-IDF half of the query must appear in evidence."""
        sup = self.support(query, evidence, evidence_parts=evidence_parts)
        keys = self._key_terms(sup.terms)
        if not keys:
            return False
        return all(sup.ok(t) for t in keys)

    def missing_key_tokens(self, query: str, evidence: str) -> list[str]:
        """High-IDF query terms the evidence does not support (for traces)."""
        sup = self.support(query, evidence)
        return [t.token for t in self._key_terms(sup.terms) if not sup.ok(t)]

    def missing_terms(
        self, query: str, evidence: str, *, evidence_parts: Sequence[str] | None = None, k: int = 6
    ) -> list[str]:
        """Salient query terms ``evidence`` does not support, for refusal explanations.

        The high-IDF key terms come first (they are what the key-token gate
        checks), then the rest, each group by weight; at most ``k``.
        """
        sup = self.support(query, evidence, evidence_parts=evidence_parts)
        keys = self._key_terms(sup.terms)
        key_ids = {t.token for t in keys}
        rest = sorted((t for t in sup.terms if t.token not in key_ids), key=lambda t: t.weight, reverse=True)
        return [t.token for t in [*keys, *rest] if not sup.ok(t)][:k]

    def coverage(
        self, query: str, evidence: str, *, evidence_parts: Sequence[str] | None = None
    ) -> tuple[float, list[str]]:
        sup = self.support(query, evidence, evidence_parts=evidence_parts)
        return self._coverage(sup)

    @staticmethod
    def _coverage(sup: Support) -> tuple[float, list[str]]:
        if not sup.terms:
            return 0.0, []
        hit = [t for t in sup.terms if sup.ok(t)]
        present = sum(t.weight for t in hit)
        total = sum(t.weight for t in sup.terms)
        overlap = [t.token for t in hit]
        if total <= 0:
            return 0.0, overlap
        return present / total, overlap

    def nonkey_unsupported(self, sup: Support, part_forms: frozenset[str] = frozenset()) -> list[str]:
        """Non-key salient terms the rule says must be supported but are not.

        The key gate checks only the high-IDF half of the query, so a corpus word in the
        low half may be missing from the evidence and the query still answers on the
        other terms' coverage (``What is the Vault AppRole token schedule?``). Rules:
        ``off`` (shipped), ``all`` (every non-key term), ``corpus`` (non-key terms that
        are the corpus's own words: known, typo-fixed or identifiers; outside words with
        a substitute or unknown fillers keep the old leniency), ``idf`` (non-key terms
        whose IDF is at least the ``nonkey_idf_quantile`` of corpus IDFs).

        ``part_forms`` (from ``evidence_part_forms``; empty unless ``nonkey_parts`` is on)
        lets a plain non-key word be supported by a compound part of an evidence token
        (``checkout`` by the pager name ``checkout-primary``). Only the word itself (or its
        plural/singular form) counts, not its synonym alts. It never touches the key
        gate or the coverage score, and identifiers stay exact-only.
        """
        if self.nonkey_rule == "off" or not sup.terms:
            return []
        keys = {t.token for t in self._key_terms(sup.terms)}
        out = []
        for t in sup.terms:
            if t.token in keys or sup.ok(t):
                continue
            # The word itself only: synonym alts of a part would let 'token' ride on
            # 'secret' inside 'platform-secrets' (found by the unit test, 2026-11-10).
            if part_forms and t.kind != "identifier" and t.token in part_forms:
                continue
            if self.nonkey_rule == "corpus" and t.kind not in CORPUS_KINDS:
                continue
            if self.nonkey_rule == "idf" and t.weight < self.nonkey_min_idf:
                continue
            out.append(t.token)
        return out

    def chunk_support(self, query: str, evidence: str) -> tuple[float, bool]:
        """(coverage, key gate) for one chunk's evidence string, one pass."""
        sup = self.support(query, evidence)
        keys = self._key_terms(sup.terms)
        keys_ok = bool(keys) and all(sup.ok(t) for t in keys)
        return self._coverage(sup)[0], keys_ok

    def support_score(self, query: str, evidence: str) -> float:
        """Coverage, zeroed when the key-token gate fails."""
        cov, _ = self.coverage(query, evidence)
        if not self.keys_supported(query, evidence):
            return 0.0
        return cov

    def check(
        self,
        query: str,
        evidence_chunks: list[Chunk],
        answer: str | None,
        threshold: float | None = None,
    ) -> GroundingResult:
        thresh = self.threshold if threshold is None else threshold
        parts = [f"{c.title} {c.text}" for c in evidence_chunks]
        evidence = " ".join(parts)
        sup = self.support(query, evidence, evidence_parts=parts)
        q_cov, overlap = self._coverage(sup)
        keys = self._key_terms(sup.terms)
        keys_ok = bool(evidence_chunks) and bool(keys) and all(sup.ok(t) for t in keys)
        if answer:
            # The draft is extracted from the evidence: lexical coverage only.
            a_cov, _ = self._coverage(self.support(answer, evidence, semantic=False))
        else:
            a_cov = 0.0
        answer_ok = (not answer) or a_cov >= 0.50
        part_forms = evidence_part_forms(evidence, self.nonkey_parts) if self.nonkey_rule != "off" else frozenset()
        nonkey_missing = self.nonkey_unsupported(sup, part_forms)
        passed = (
            q_cov >= thresh
            and keys_ok
            and not nonkey_missing
            and bool(evidence_chunks)
            and answer_ok
            and bool(answer)
        )
        return GroundingResult(
            passed=passed,
            query_coverage=q_cov,
            answer_coverage=a_cov,
            threshold=thresh,
            overlap_tokens=overlap,
            semantic_rescued=sorted(sup.rescued),
            semantic_similarity=sup.similarity,
            translation_rescued=[f"{t.query_word}<-{t.evidence_word}" for t in sup.translated],
            passage_rescued=[f"{t.query_word}<-{t.evidence_word}" for t in sup.passage],
            passage_probability=sup.passage_prob,
            nonkey_unsupported=nonkey_missing,
        )
