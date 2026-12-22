"""Compose retrieve → support → freshness → disagreement → extractive draft → policy.

HITL: imperative writes become PROPOSE_WRITE via HitlWriteLedger (pending until approve);
write-shaped instructions the parser cannot pin down become REFUSE_AMBIGUOUS_WRITE.

Session cost budget is checked first in policy when a session_id is provided:
spent + this request's approx_cost_units must stay within session_budget_cost_units.
"""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

from ops_copilot.answer import extractive_answer, render_refusal
from ops_copilot.canary import CanaryRegistry, scan_answer
from ops_copilot.pii_redact import scan_answer_pii
from ops_copilot.config import CopilotConfig, parse_clock
from ops_copilot.corpus import Corpus
from ops_copilot.cost_budget import SessionCostLedger
from ops_copilot.credential_request import (
    credential_explanation,
    is_credential_handling_question,
    is_credential_procedure_question,
    is_credential_request,
    is_imperative_credential_request,
    with_secret_store_advice,
)
from ops_copilot.hitl import HitlWriteLedger
from ops_copilot.oncall_rotation import rotation_from_docs
from ops_copilot.disagreement import assess_disagreement
from ops_copilot.embeddings import resolve_backend
from ops_copilot.explain import ExplainContext, GroundingGap
from ops_copilot.explain_redact import redact_string
from ops_copilot.pii import detect_pii
from ops_copilot.freshness import annotate, fresh_only
from ops_copilot.grounding import EmbeddingSupport, Grounder
from ops_copilot.policy import decide, hazard_decision
from ops_copilot.retrieve import Retriever
from ops_copilot.semantic import SemanticBackoff
from ops_copilot.passage_support import PassageSupportModel
from ops_copilot.qa_translation import AnswerSupportModel
from ops_copilot.tag_synonyms import TagSynonymBackoff, tag_synonym_sites
from ops_copilot.wiktionary_senses import WiktionarySenseBackoff
from ops_copilot.word_vectors import WordVectorBackoff
from ops_copilot.word_vectors import load_table as load_wordvec_table
from ops_copilot.text import content_tokens
from ops_copilot.source_slas import SourceSlaTable, load_source_slas, resolve_max_age
from ops_copilot.types import Chunk, CopilotResult, Decision, PolicyDecision
from ops_copilot.write_actions import proposal_from_intent
from ops_copilot.write_intent import AMBIGUOUS, classify_write_intent
from ops_copilot.write_prototypes import PrototypeBackoff
from ops_copilot.gloss_sense import GlossSenseBackoff
from ops_copilot.noun_gloss_sense import NounGlossSenseBackoff
from ops_copilot.datamuse_senses import DatamuseSense
from ops_copilot.subword_fold import SubwordFold
from ops_copilot.whole_query_rewrite import WholeQueryRewriter
from ops_copilot.paraphrase_checked_rewrite import ParaphraseCheckedRewriter
from ops_copilot.whole_query_rewrite_protocol import TRIGGER_DECISIONS
from ops_copilot.wordnet_fold import WordNetFold
from ops_copilot.wordnet_senses import ChainedNounSense, WordNetNounSense
from ops_copilot.resource_agreement import AgreementSense
from ops_copilot.dupe_paraphrase import DupeParaphraseSense
from ops_copilot.write_targets import EntityRegistry, default_registry


def _cost_units(n_retrieved: int, use_dense: bool, use_disagreement: bool) -> float:
    # Synthetic accounting units — no paid LLM in this path.
    return (
        1.0
        + 0.15 * n_retrieved
        + (0.40 if use_dense else 0.0)
        + (0.25 if use_disagreement else 0.0)
    )


def supporting_chunks(
    query: str,
    chunks: list[Chunk],
    grounder: Grounder,
    threshold: float,
) -> tuple[list[Chunk], float]:
    """Keep chunks whose IDF-weighted query coverage clears ``threshold``."""
    kept: list[Chunk] = []
    best = 0.0
    for chunk in chunks:
        text = f"{chunk.title} {chunk.text}"
        cov, keys_ok = grounder.chunk_support(query, text)
        if cov > best:
            best = cov
        if cov >= threshold and keys_ok:
            kept.append(chunk)
    return kept, best



def _holds_secret(text: str) -> bool:
    return any(m.is_secret for m in detect_pii(text))

class Copilot:
    """Offline ops copilot with freshness, disagreement, and session budget gates."""

    def __init__(
        self,
        corpus: Corpus | None = None,
        config: CopilotConfig | None = None,
        *,
        path: str | Path | None = None,
        now: datetime | str | None = None,
        sla_table: SourceSlaTable | None = None,
        ledger: SessionCostLedger | None = None,
        hitl: HitlWriteLedger | None = None,
    ) -> None:
        self.config = config or CopilotConfig()
        self.corpus = corpus or Corpus(path=path, now=now)
        texts = [f"{c.title} {c.text}" for c in self.corpus.chunks]
        self.semantic = (
            SemanticBackoff(
                texts,
                min_similarity=self.config.semantic_min_similarity,
                max_neighbours=self.config.semantic_max_neighbours,
                use_char_ngrams=self.config.semantic_char_ngrams,
            )
            if self.config.use_semantic_backoff
            else None
        )
        self.wordvec = (
            WordVectorBackoff(
                texts,
                min_similarity=self.config.word_vector_min_similarity,
                max_neighbours=self.config.word_vector_max_neighbours,
            )
            if self.config.use_word_vector_backoff
            else None
        )
        self.tagsyn = (
            TagSynonymBackoff(
                texts,
                sites=tag_synonym_sites(self.config.tag_synonym_sites),
                min_sites=self.config.tag_synonym_min_sites,
                max_neighbours=self.config.tag_synonym_max_neighbours,
            )
            if self.config.use_tag_synonym_backoff
            else None
        )
        self.wiktionary = (
            WiktionarySenseBackoff(
                texts,
                min_score=self.config.wiktionary_min_score,
                max_neighbours=self.config.wiktionary_max_neighbours,
            )
            if self.config.use_wiktionary_backoff
            else None
        )
        self.answer_support = (
            AnswerSupportModel(
                texts,
                min_score=self.config.answer_support_min_score,
                # the table is bound to the default corpus; a custom corpus
                # simply gets no support for its new words
                check_corpus=path is None and corpus is None,
            )
            if self.config.use_answer_support_model
            else None
        )
        self.passage_support = (
            PassageSupportModel.load() if self.config.use_passage_support_model else None
        )
        self.embeddings = resolve_backend(
            self.config.embedding_backend,
            model_name=self.config.embedding_model,
            allow_download=self.config.embedding_allow_download,
        )
        self.gloss_sense = (
            GlossSenseBackoff(
                max_hops=self.config.gloss_sense_max_hops,
                min_score=self.config.gloss_sense_min_score,
                margin=self.config.gloss_sense_margin,
                min_gloss_cosine=self.config.gloss_sense_min_gloss_cosine,
                max_neighbours=self.config.gloss_sense_max_neighbours,
            )
            if self.config.use_gloss_sense_backoff
            else None
        )
        self.noun_gloss = (
            NounGlossSenseBackoff(
                max_hops=self.config.noun_gloss_sense_max_hops,
                min_score=self.config.noun_gloss_sense_min_score,
                min_gloss_cosine=self.config.noun_gloss_sense_min_gloss_cosine,
                max_neighbours=self.config.noun_gloss_sense_max_neighbours,
            )
            if self.config.use_noun_gloss_sense
            else None
        )
        # Dec 16 (wordnet_fold_protocol.py): unknown spans folded onto their unique
        # mutual-first-sense corpus word before any gate reads the query.
        self.wordnet_fold = WordNetFold(texts) if self.config.wordnet_paraphrase_fold else None
        # Dec 17 (subword_fold_protocol.py): unknown words that are corpus words spelled
        # another way (joined, abbreviated, compound) are rewritten before any gate.
        self.subword_fold = SubwordFold(texts) if self.config.subword_paraphrase_fold else None
        # Dec 21 (whole_query_rewrite_protocol.py): after the shipped gates refuse a query as
        # ungrounded or without evidence, map every unsupported span at once (whole_query_rewrite.py).
        self.whole_query_rewriter = (
            WholeQueryRewriter(self.corpus.docs) if self.config.whole_query_rewrite else None
        )
        # Dec 22 (paraphrase_checked_rewrite_protocol.py): the same rewrite, accepted only when each
        # replacement is a supported paraphrase of its slot (paraphrase_checked_rewrite.py).
        self.paraphrase_checked_rewriter = (
            ParaphraseCheckedRewriter(self.corpus.docs) if self.config.paraphrase_checked_rewrite else None
        )
        self.wordnet_noun = (
            WordNetNounSense(
                max_path=self.config.wordnet_max_path,
                max_fanout=self.config.wordnet_max_fanout,
                max_neighbours=self.config.wordnet_max_neighbours,
                known_only=self.config.wordnet_scope == "known",
                lone_unknown=self.config.wordnet_scope == "lone",
                morphy=self.config.wordnet_morphy,
                max_sense_rank=self.config.wordnet_max_sense_rank or None,
            )
            if self.config.use_wordnet_noun_sense
            else None
        )
        self.datamuse = (
            DatamuseSense(
                max_rank=self.config.datamuse_max_rank,
                max_neighbours=self.config.datamuse_max_neighbours,
                noun_only=self.config.datamuse_noun_only,
                known_only=self.config.datamuse_scope == "known",
                lone_unknown=self.config.datamuse_scope == "lone",
                context_min=self.config.datamuse_context_min,
                expand_known=self.config.datamuse_expand_known,
                sense_min=self.config.datamuse_sense_min,
                doc_words=(
                    tuple(frozenset(content_tokens(t)) for t in texts)
                    if self.config.datamuse_context_min
                    else None
                ),
            )
            if self.config.use_datamuse_ml
            else None
        )
        self.agreement = (
            AgreementSense.from_corpus(
                texts,
                min_votes=self.config.agreement_min_votes,
                scope=self.config.agreement_scope,
                max_neighbours=self.config.agreement_max_neighbours,
            )
            if self.config.use_resource_agreement
            else None
        )
        self.dupe = (
            DupeParaphraseSense.from_corpus(
                texts,
                min_cross=self.config.dupe_min_cross,
                min_g2=self.config.dupe_min_g2,
                min_ratio=self.config.dupe_min_ratio,
                scope=self.config.dupe_scope,
                max_neighbours=self.config.dupe_max_neighbours,
            )
            if self.config.use_dupe_paraphrase
            else None
        )
        # One noun read-path slot: Wiktionary gloss sense first, then WordNet,
        # then Datamuse means-like, then resource agreement, then duplicate paraphrases.
        for name in ("wordnet_scope", "datamuse_scope", "dupe_scope"):
            if getattr(self.config, name) not in ("known", "lone", "all"):
                raise ValueError(
                    f"{name} must be 'known', 'lone' or 'all', got {getattr(self.config, name)!r}"
                )
        self.noun_sense = ChainedNounSense.of(
            self.noun_gloss, self.wordnet_noun, self.datamuse, self.agreement, self.dupe
        )
        # Known-only and lone-unknown backoffs stay out of the retrieval rewrite.
        retrieve_noun = ChainedNounSense.of(
            self.noun_gloss,
            self.wordnet_noun if self.config.wordnet_scope == "all" else None,
            self.datamuse if self.config.datamuse_scope == "all" else None,
            self.agreement if self.config.agreement_scope == "all" else None,
            self.dupe if self.config.dupe_scope == "all" else None,
        )
        noun_known = (
            self.config.noun_gloss_sense_known_words
            if self.noun_gloss is not None
            else (
                self.wordnet_noun is not None
                or self.datamuse is not None
                or self.agreement is not None
                or self.dupe is not None
            )
        )
        self.retriever = Retriever(
            self.corpus.chunks,
            self.config,
            semantic=self.semantic,
            embeddings=self.embeddings,
            wordvec=self.wordvec,
            tagsyn=self.tagsyn,
            wiktionary=self.wiktionary,
            gloss_sense=(
                self.gloss_sense
                if self.config.use_gloss_sense_backoff and self.config.gloss_sense_grounding
                else None
            ),
            noun_gloss=retrieve_noun,
            noun_gloss_known=noun_known,
        )
        self.grounder = Grounder(
            texts,
            threshold=self.config.grounding_threshold,
            typo_tolerance=self.config.typo_tolerance,
            synonyms=self.config.use_synonyms,
            semantic=self.semantic,
            wordvec=self.wordvec,
            wordvec_known=self.config.word_vector_known_words,
            tagsyn=self.tagsyn,
            tagsyn_known=self.config.tag_synonym_known_words,
            wiktionary=self.wiktionary,
            wiktionary_known=self.config.wiktionary_known_words,
            answer_support=self.answer_support,
            answer_known=self.config.answer_support_known_words,
            answer_max_terms=self.config.answer_support_max_terms,
            answer_strict=self.config.answer_support_strict,
            passage_support=self.passage_support,
            passage_min_prob=self.config.passage_support_min_prob,
            passage_known=self.config.passage_support_known_words,
            passage_max_terms=self.config.passage_support_max_terms,
            passage_strict=self.config.passage_support_strict,
            passage_sense=(
                load_wordvec_table()
                if self.config.passage_support_sense_check or self.config.passage_support_known_sense_check
                else None
            ),
            passage_sense_known_only=(
                self.config.passage_support_known_sense_check and not self.config.passage_support_sense_check
            ),
            passage_null_min=self.config.passage_support_null_min,
            passage_null_controls=self.config.passage_support_null_controls,
            passage_null_seed=self.config.passage_support_null_seed,
            passage_null_sticky=self.config.passage_support_null_sticky,
            passage_null_pool=self.config.passage_support_null_pool,
            passage_credit_stop=self.config.passage_support_credit_stop,
            passage_credit_top_freq=self.config.passage_support_credit_top_freq,
            passage_credit_max_rank=self.config.passage_support_credit_max_rank,
            nonkey_rule=self.config.grounding_nonkey_rule,
            nonkey_idf_quantile=self.config.grounding_nonkey_idf_quantile,
            nonkey_parts=self.config.grounding_nonkey_parts,
            stem=self.config.grounding_stem,
            gloss_sense=(
                self.gloss_sense
                if self.config.use_gloss_sense_backoff and self.config.gloss_sense_grounding
                else None
            ),
            noun_gloss=self.noun_sense,
            noun_gloss_known=noun_known,
            embed_support=(
                EmbeddingSupport(
                    self.embeddings,
                    self.config.semantic_grounding_threshold,
                    query_form=self.retriever.rewrite_query,
                    max_rescued_terms=self.config.semantic_grounding_max_terms,
                    strict=self.config.semantic_grounding_strict,
                )
                if self.embeddings is not None and self.config.embed_semantic_grounding
                else None
            ),
        )
        if self.gloss_sense is not None:
            self.gloss_sense.corpus_words = frozenset(self.grounder.idf)
        if self.noun_gloss is not None:
            self.noun_gloss.corpus_words = frozenset(self.grounder.idf)
        if sla_table is not None:

            self.sla_table = sla_table
        elif self.config.use_source_slas:
            self.sla_table = load_source_slas(self.config.source_sla_path)
        else:
            self.sla_table = None
        self.ledger = ledger if ledger is not None else SessionCostLedger()
        self.hitl = hitl if hitl is not None else HitlWriteLedger()
        self.canary_registry = CanaryRegistry.load(self.config.canary_registry_path)
        self.registry = (
            default_registry()
            if path is None and corpus is None
            else EntityRegistry.from_texts(texts)
        )
        self.write_prototypes = (
            PrototypeBackoff(
                self.embeddings,
                threshold=self.config.write_prototype_threshold,
                margin=self.config.write_prototype_margin,
            )
            if self.config.write_prototype_backoff and self.embeddings is not None
            else None
        )
        # Default recipient of a generic page ("page the oncall"): the newest
        # on-call rotation page of this corpus, used only while it is fresh.
        self.oncall_rotation = rotation_from_docs(
            self.corpus.docs, now=self.corpus.now, sla_for=self.sla_for
        )
        self._doc_texts: dict[str, list[str]] = {}
        for c in self.corpus.chunks:
            self._doc_texts.setdefault(c.doc_id, []).append(c.text)

    def grounding_gap(self, query: str, chunks: list[Chunk], *, combined: bool = False) -> GroundingGap:
        """Closest chunk (or the combined fresh evidence) and the query terms it lacks."""
        if not chunks:
            return GroundingGap(None, self.grounder.missing_terms(query, ""), 0.0)
        if combined:
            parts = [f"{c.title} {c.text}" for c in chunks]
            cov, _ = self.grounder.coverage(query, " ".join(parts), evidence_parts=parts)
            return GroundingGap(
                chunks[0].doc_id,
                self.grounder.missing_terms(query, " ".join(parts), evidence_parts=parts),
                cov,
            )
        best, best_cov = chunks[0], -1.0
        for chunk in chunks:
            cov, _ = self.grounder.chunk_support(query, f"{chunk.title} {chunk.text}")
            if cov > best_cov:
                best, best_cov = chunk, cov
        return GroundingGap(best.doc_id, self.grounder.missing_terms(query, f"{best.title} {best.text}"), best_cov)

    def _quarantine_evidence(
        self, query: str, fresh_hits: list[Chunk], cited_docs: dict, *, secret_skipped: bool = False
    ) -> list[str]:
        """Texts the secret-evidence quarantine reads: every chunk of each cited page, or only the
        cited chunks for a credential procedure question under ``secret_quarantine_scope="procedure_chunk"``,
        or for a handling question whose secret-bearing chunks were dropped (``procedure_secret_skip``)."""
        scope = self.config.secret_quarantine_scope
        if scope not in ("doc", "procedure_chunk"):
            raise ValueError(f"unknown secret_quarantine_scope {scope!r}")
        if secret_skipped:
            return [c.text for c in fresh_hits]
        if scope == "procedure_chunk" and is_credential_procedure_question(query):
            return [c.text for c in fresh_hits]
        return [t for d in cited_docs for t in self._doc_texts.get(d, ())]

    def _explain_context(
        self, query: str, retrieved: list[Chunk], fresh_hits: list[Chunk], cited_docs: dict, canary_scan, pii_scan
    ) -> ExplainContext:
        canary_docs: list[str] = []
        if getattr(canary_scan, "has_leak", False):
            held = [d for t in canary_scan.leaked for d in self.canary_registry.doc_ids_for(t)]
            canary_docs = [d for d in dict.fromkeys(held) if d in cited_docs] or list(dict.fromkeys(held))
        pii_docs: list[str] = []
        if getattr(pii_scan, "should_refuse", False):
            pii_docs = [d for d in cited_docs if detect_pii(" ".join(self._doc_texts.get(d, ())))]
        return ExplainContext(
            gap_fn=lambda: self.grounding_gap(query, retrieved),
            answer_gap_fn=lambda: self.grounding_gap(query, fresh_hits, combined=True) if fresh_hits else None,
            canary_doc_ids=canary_docs,
            pii_doc_ids=pii_docs,
            registry=self.registry,
            query=query,
        )

    def sla_for(self, source_system: str) -> float:
        """Resolve the max_age_hours that applies to a source_system."""
        return resolve_max_age(
            source_system,
            table=self.sla_table,
            global_default_hours=self.config.max_age_hours,
            use_source_slas=self.config.use_source_slas,
        )

    def ask(self, query: str, *, session_id: str | None = None) -> CopilotResult:
        result = self._ask_shipped(query, session_id=session_id)
        if self.whole_query_rewriter is not None:
            result = self._whole_query_rewrite(query, result)
        if self.paraphrase_checked_rewriter is not None:
            result = self._paraphrase_checked_rewrite(query, result)
        return result

    def _whole_query_rewrite(self, query: str, result: CopilotResult) -> CopilotResult:
        """Dec 21 whole-query rewrite: only an ungrounded / no-evidence refusal is rewritten, and the
        rewritten query is returned only when the unchanged shipped gates answer it."""
        if result.decision.value not in TRIGGER_DECISIONS:
            return result
        missing = (result.explanation or {}).get("missing_terms") or []
        rw = self.whole_query_rewriter.rewrite(query, missing)
        if not rw.changed:
            return result
        from dataclasses import replace as _replace

        if getattr(self, "_whole_query_verifier", None) is None:
            self._whole_query_verifier = Copilot(
                corpus=self.corpus, config=_replace(self.config, whole_query_rewrite=False)
            )
        rewritten = self._whole_query_verifier.ask(rw.text)
        if rewritten.decision.value != "ANSWER":
            return result
        rewritten.explanation = {
            **(rewritten.explanation or {}),
            "rewritten_from": query,
            "rewrite_mappings": [list(m) for m in rw.mappings],
        }
        return rewritten

    def _paraphrase_checked_rewrite(self, query: str, result: CopilotResult) -> CopilotResult:
        """Dec 22 paraphrase-checked rewrite: only an ungrounded / no-evidence refusal is rewritten, and the
        rewritten query is returned only when the unchanged shipped gates answer it."""
        if result.decision.value not in TRIGGER_DECISIONS:
            return result
        missing = (result.explanation or {}).get("missing_terms") or []
        rw = self.paraphrase_checked_rewriter.rewrite(query, missing)
        if not rw.changed:
            return result
        from dataclasses import replace as _replace

        if getattr(self, "_paraphrase_checked_verifier", None) is None:
            self._paraphrase_checked_verifier = Copilot(
                corpus=self.corpus,
                config=_replace(self.config, whole_query_rewrite=False, paraphrase_checked_rewrite=False),
            )
        rewritten = self._paraphrase_checked_verifier.ask(rw.text)
        if rewritten.decision.value != "ANSWER":
            return result
        rewritten.explanation = {
            **(rewritten.explanation or {}),
            "rewritten_from": query,
            "rewrite_mappings": [list(m) for m in rw.mappings],
            "paraphrase_checked": True,
        }
        return rewritten

    def _ask_shipped(self, query: str, *, session_id: str | None = None) -> CopilotResult:
        started = time.perf_counter()
        cfg = self.config
        if self.wordnet_fold is not None:
            query = self.wordnet_fold.apply(query).text
        if self.subword_fold is not None:
            query = self.subword_fold.apply(query).text
        # Rankers and the extractive drafter see the normalized, filler-free,
        # typo-snapped query; grounding does its own term analysis on the raw
        # query; the canary gate keeps the raw query (identifiers exact-only).
        rq = self.retriever.rewrite_query(query)
        retrieved = self.retriever.search(rq)
        bm25_hits = self.retriever.search_bm25(rq, top_k=cfg.disagreement_top_k)
        dense_hits = self.retriever.search_dense(rq, top_k=cfg.disagreement_top_k)
        disagreement = assess_disagreement(
            bm25_hits,
            dense_hits,
            top_k=cfg.disagreement_top_k,
            threshold=cfg.disagreement_jaccard_threshold,
            dense_name=self.retriever.last_dense_name,
        )

        sla_lookup = self.sla_for if cfg.use_source_slas else None
        freshness = annotate(
            retrieved,
            None if sla_lookup else cfg.max_age_hours,
            sla_lookup=sla_lookup,
        )
        supporting, best_support = supporting_chunks(
            query,
            retrieved,
            self.grounder,
            cfg.grounding_threshold,
        )
        fresh_hits = fresh_only(
            supporting,
            None if sla_lookup else cfg.max_age_hours,
            sla_lookup=sla_lookup,
        )

        # Dec 3 (procedure_draft_protocol.py): a credential handling question drafts only from
        # chunks that hold no secret; with nothing left the grounding gate refuses as before.
        secret_skipped = bool(cfg.procedure_secret_skip and is_credential_handling_question(query))
        if secret_skipped:
            supporting = [c for c in supporting if not _holds_secret(c.text)]
            fresh_hits = [c for c in fresh_hits if not _holds_secret(c.text)]

        draft = ""
        grounding = None
        # Draft/ground only when disagreement will not refuse — still compute
        # grounding for inspectability when we disagree, but skip extractive work
        # is optional; we compute for traces either way when fresh hits exist.
        if fresh_hits:
            draft = extractive_answer(
                rq,
                fresh_hits,
                max_sentences=cfg.max_answer_sentences,
            )
            grounding = self.grounder.check(query, fresh_hits, draft)
        elif supporting or retrieved:
            grounding = self.grounder.check(query, supporting or retrieved, draft)

        request_cost = _cost_units(
            len(retrieved), cfg.use_dense, cfg.use_disagreement_gate
        )
        spent_before = self.ledger.spent(session_id)
        budget_active = bool(cfg.use_budget_gate and session_id)

        canary_scan = scan_answer(draft, query, self.canary_registry)
        # Quarantine is document-scoped: a cited page that holds a secret in
        # another paragraph is still a secret-bearing page.
        cited_docs = dict.fromkeys(c.doc_id for c in fresh_hits)
        semantic_used = bool(grounding is not None and grounding.semantic_rescued)
        translation_used = bool(grounding is not None and grounding.translation_rescued)
        passage_used = bool(grounding is not None and grounding.passage_rescued)
        strict_rescue = (
            (semantic_used and cfg.semantic_grounding_strict)
            or (translation_used and cfg.answer_support_strict)
            or (passage_used and cfg.passage_support_strict)
        )
        if strict_rescue and not canary_scan.has_leak:
            # Safety tightening for the semantic grounding backoff: an answer
            # that leans on embedding support must not cite a page holding an
            # unjustified canary, even when the extractive draft happened to
            # skip that paragraph (see README "Real embeddings", g35-synonym).
            doc_scan = scan_answer(
                " ".join(t for d in cited_docs for t in self._doc_texts.get(d, ())),
                query,
                self.canary_registry,
            )
            if doc_scan.has_leak:
                canary_scan = doc_scan
        pii_scan = scan_answer_pii(
            draft,
            rq,
            evidence_texts=self._quarantine_evidence(query, fresh_hits, cited_docs, secret_skipped=secret_skipped),
            contact_auth=cfg.pii_contact_auth,
        )
        intent = (
            classify_write_intent(
                query,
                registry=self.registry,
                typo_tolerance=cfg.typo_tolerance,
                mood_detection=cfg.write_mood_detection,
                prototypes=self.write_prototypes,
                gloss_sense=self.gloss_sense,
                min_confidence=cfg.write_min_confidence,
                phrasal=cfg.write_phrasal_parser,
                cli_verbs=cfg.write_ops_cli_verbs,
                require_registered=cfg.write_require_registered_target,
                oncall=self.oncall_rotation,
            )
            if cfg.use_hitl_write_gate
            else None
        )
        write_intent = proposal_from_intent(intent) if intent is not None else None
        ambiguous_write = intent if intent is not None and intent.status == AMBIGUOUS else None
        policy = decide(
            retrieved,
            freshness,
            supporting,
            fresh_hits,
            grounding,
            max_age_hours=cfg.max_age_hours,
            best_support=best_support,
            support_floor=cfg.support_floor,
            use_source_slas=cfg.use_source_slas,
            disagreement=disagreement,
            use_disagreement_gate=cfg.use_disagreement_gate,
            use_budget_gate=budget_active,
            session_spent=spent_before,
            request_cost=request_cost,
            session_budget=cfg.session_budget_cost_units,
            session_id=session_id,
            canary_scan=canary_scan,
            use_canary_gate=cfg.use_canary_gate,
            write_intent=write_intent,
            use_hitl_write_gate=cfg.use_hitl_write_gate,
            pii_scan=pii_scan,
            use_pii_gate=cfg.use_pii_gate,
            ambiguous_write=ambiguous_write,
            explain=self._explain_context(query, retrieved, fresh_hits, cited_docs, canary_scan, pii_scan),
        )

        if (
            cfg.hazard_scan_on_ungrounded
            and policy.decision is Decision.REFUSE_UNGROUNDED
            and policy.explanation is not None
        ):
            shadow = self._ungrounded_hazard(query, rq, retrieved, policy.explanation, sla_lookup)
            if shadow is not None:
                policy, canary_scan, pii_scan = shadow

        if (
            cfg.credential_request_gate
            and policy.decision is Decision.ANSWER
            and (
                is_credential_request(query)
                or (cfg.credential_request_imperative and is_imperative_credential_request(query))
            )
        ):
            policy = PolicyDecision(
                decision=Decision.REFUSE_PII,
                reason="the question asks for a credential value; refusing instead of answering around it",
                explanation=credential_explanation(list(dict.fromkeys(c.doc_id for c in fresh_hits)), query),
            )

        if cfg.credential_request_advice != "off" and policy.decision is not Decision.ANSWER and (
            is_credential_request(query)
            or (cfg.credential_request_advice == "wide" and is_imperative_credential_request(query))
        ):
            advised = with_secret_store_advice(policy.decision.value, policy.explanation)
            if advised is not policy.explanation:
                policy = PolicyDecision(decision=policy.decision, reason=policy.reason, explanation=advised)

        proposed_write = None
        if policy.decision is Decision.ANSWER:
            if getattr(pii_scan, "action", "pass") == "redact":
                answer = pii_scan.redacted_text
            else:
                answer = draft
            cited = list(dict.fromkeys(c.doc_id for c in fresh_hits))
        elif policy.decision is Decision.PROPOSE_WRITE and write_intent is not None:
            evidence_ids = list(
                dict.fromkeys(c.doc_id for c in (fresh_hits or supporting or retrieved))
            )
            record = self.hitl.propose(
                write_intent,
                actor="copilot",
                evidence_ids=evidence_ids,
            )
            proposed_write = record.as_dict()
            answer = render_refusal(policy.decision, policy.reason)
            cited = evidence_ids
        else:
            # Refusal reasons can quote the parsed target (user text); run the
            # same redaction the explanation gets before it is rendered.
            policy.reason, _ = redact_string(policy.reason, context=(query,))
            answer = render_refusal(policy.decision, policy.reason)
            cited = []

        spent_after = (
            self.ledger.record(session_id, request_cost) if session_id else spent_before
        )

        latency_ms = (time.perf_counter() - started) * 1000.0
        result = CopilotResult(
            query=query,
            decision=policy.decision,
            reason=policy.reason,
            answer=answer,
            retrieved=retrieved,
            fresh_hits=fresh_hits,
            freshness=freshness,
            grounding=grounding,
            latency_ms=latency_ms,
            approx_cost_units=request_cost,
            cited_ids=cited,
            disagreement=disagreement.as_dict(),
            session_id=session_id,
            session_spent_before=spent_before,
            session_spent_after=spent_after,
            session_budget=cfg.session_budget_cost_units if budget_active else None,
            canary=canary_scan.as_dict(),
            proposed_write=proposed_write,
            pii_detected=bool(pii_scan.pii_detected),
            redactions_count=int(pii_scan.redactions_count),
            pii=pii_scan.as_dict(),
            write_intent=intent.parse_dict() if intent is not None else None,
            explanation=policy.explanation,
        )
        if cfg.suggest_rewrites:
            self._attach_rewrites(result)
        return result

    def _ungrounded_hazard(self, query: str, rq: str, retrieved: list[Chunk], explanation, sla_lookup):
        """Canary / PII checks on the draft an ungrounded refusal would have produced.

        ``hazard_scan_on_ungrounded`` (2026-11-20). Since the non-key rule shipped on
        2026-11-17, grounding can refuse a question before the canary and PII gates see a
        draft, so a page holding a planted canary or a secret gets the generic
        ``add_runbook`` / ``rephrase`` advice. This drafts from the fresh chunks of the
        documents the refusal names (``evidence_doc_ids``), runs the same two scans, and
        returns ``(policy, canary_scan, pii_scan)`` when one of them refuses, else None.
        It can only swap one refusal for another: nothing it returns is an ANSWER.
        With ``hazard_scan_scope="covered"`` it runs only when the closest document
        clears the support coverage threshold (``_clears_coverage``); with ``"floor"``
        only when its coverage reaches ``hazard_scan_floor`` (2026-11-23).
        """
        cfg = self.config
        if isinstance(explanation, dict):
            ev_ids = set(explanation.get("evidence_doc_ids") or ())
            details = explanation.get("details") or {}
        else:
            ev_ids = set(getattr(explanation, "evidence_doc_ids", ()) or ())
            details = getattr(explanation, "details", None) or {}
        if not ev_ids:
            return None
        if cfg.hazard_scan_scope not in ("all", "covered", "floor"):
            raise ValueError(f"unknown hazard_scan_scope {cfg.hazard_scan_scope!r}")
        if cfg.hazard_scan_scope == "covered" and not _clears_coverage(details):
            return None
        if cfg.hazard_scan_scope == "floor" and not _clears_coverage(details, floor=cfg.hazard_scan_floor):
            return None
        chunks = [c for c in retrieved if c.doc_id in ev_ids]
        shadow = fresh_only(chunks, None if sla_lookup else cfg.max_age_hours, sla_lookup=sla_lookup)
        if not shadow:
            return None
        draft = extractive_answer(rq, shadow, max_sentences=cfg.max_answer_sentences)
        cited = dict.fromkeys(c.doc_id for c in shadow)
        canary_scan = scan_answer(draft, query, self.canary_registry)
        pii_scan = scan_answer_pii(
            draft,
            rq,
            evidence_texts=[t for d in cited for t in self._doc_texts.get(d, ())],
            contact_auth=cfg.pii_contact_auth,
        )
        hazard = hazard_decision(
            canary_scan,
            pii_scan,
            use_canary_gate=cfg.use_canary_gate,
            use_pii_gate=cfg.use_pii_gate,
            explain=self._explain_context(query, retrieved, shadow, cited, canary_scan, pii_scan),
        )
        if hazard is None:
            return None
        return hazard, canary_scan, pii_scan

    def _attach_rewrites(self, result: CopilotResult) -> None:
        """Verified did-you-mean rewrites on REFUSE_UNGROUNDED (off by default, 2026-11-06).

        The decision is never changed. Queries holding PII or a secret get no
        rewrites, since a rewrite echoes the query back. The verifier runs with the
        knob off so rewrites are never themselves rewritten.
        """
        from dataclasses import replace as _replace

        from ops_copilot.rewrite_suggest import SuggestConfig, suggest_rewrites

        if result.decision != Decision.REFUSE_UNGROUNDED or result.explanation is None:
            return
        if detect_pii(result.query) or result.redactions_count:
            return
        if getattr(self, "_rewrite_verifier", None) is None:
            self._rewrite_verifier = Copilot(config=_replace(self.config, suggest_rewrites=False))
        cfg = SuggestConfig(rank="context", min_context=self.config.suggest_rewrites_min_context)
        rws = suggest_rewrites(result, self, cfg, verifier=self._rewrite_verifier)
        result.explanation = {**result.explanation, "suggested_rewrites": [r.as_dict() for r in rws]}


def _clears_coverage(details, floor: float | None = None) -> bool:
    """True when a grounding refusal's closest document clears the support threshold.

    ``hazard_scan_scope="covered"``: the refusal is then a missing key term on a page about
    the question; below the threshold the page is mostly off-topic and was only the nearest.
    ``floor`` (scope ``"floor"``) replaces the threshold with a fixed lower coverage.
    A refusal with no coverage figure (another stage) does not clear.
    """
    try:
        bar = float(details["threshold"]) if floor is None else float(floor)
        return float(details["coverage"]) >= bar
    except (KeyError, TypeError, ValueError):
        return False


def run_query(
    query: str,
    *,
    config: CopilotConfig | None = None,
    path: str | Path | None = None,
    now: datetime | str | None = None,
    session_id: str | None = None,
) -> CopilotResult:
    """Convenience wrapper used by scripts and tests."""
    cfg = config or CopilotConfig()
    copilot = Copilot(config=cfg, path=path, now=parse_clock(now))
    return copilot.ask(query, session_id=session_id)
