"""Frozen clock and default policy knobs.

A frozen evaluation clock keeps ages, golden labels, and CI deterministic.
Override ``now`` or ``OPS_COPILOT_NOW`` only for live demos.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone

EVAL_CLOCK = datetime(2026, 9, 13, 0, 0, 0, tzinfo=timezone.utc)
RNG_SEED = 42


def parse_clock(value: str | datetime | None) -> datetime:
    """Parse an ISO-8601 clock, defaulting to the frozen eval clock."""
    if value is None:
        env = os.environ.get("OPS_COPILOT_NOW")
        if env:
            return parse_clock(env)
        return EVAL_CLOCK
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class CopilotConfig:
    """Policy and retrieval knobs for a single copilot instance."""

    max_age_hours: float = 48.0
    # Verified did-you-mean rewrites on REFUSE_UNGROUNDED (rewrite_suggest.py).
    # Off: the 2026-11-06 confirm put the gold word back on 2 of 9 held-out rows
    # (1 in its own slot) against a floor of 3. Never changes a decision.
    suggest_rewrites: bool = False
    suggest_rewrites_min_context: int = 2
    # When True, freshness uses per-source SLAs (see config/source_slas.yaml)
    # with max_age_hours as the fallback for unknown sources. When False,
    # every source shares max_age_hours (v0 global-only behaviour).
    use_source_slas: bool = True
    source_sla_path: str | None = None
    top_k: int = 5
    min_retrieve_score: float = 1.15
    min_cosine: float = 0.08
    grounding_threshold: float = 0.52
    support_floor: float = 0.15
    hybrid_dense_weight: float = 0.30
    use_dense: bool = True
    max_answer_sentences: int = 2
    rng_seed: int = RNG_SEED
    # Disagreement routing: compare BM25 vs the dense retriever (TitleHashDenseStub,
    # or the MiniLM EmbeddingDenseRetriever when embeddings are on) top-k doc ids.
    use_disagreement_gate: bool = True
    disagreement_top_k: int = 1
    # Agreed when Jaccard >= threshold. With top_k=1, threshold=1.0 means
    # the two retrievers must share the same top doc_id.
    disagreement_jaccard_threshold: float = 1.0
    # Session cost budget: accumulate approx_cost_units per session_id.
    # When spent + this request would exceed the budget, policy emits REFUSE_BUDGET.
    # Gate applies only when a session_id is provided (API header/body or ask()).
    use_budget_gate: bool = True
    # Default allows ~2 typical hybrid+disagreement queries then trips on the 3rd.
    session_budget_cost_units: float = 5.0
    # Prompt-injection canary farm: refuse when draft echoes unjustified CNRY tokens.
    use_canary_gate: bool = True
    canary_registry_path: str | None = None
    # HITL write gate: imperative writes become PROPOSE_WRITE (pending) until human approve.
    use_hitl_write_gate: bool = True
    # Structured write-intent parser (write_intent.py). Mood detection off is
    # the "lexicon parser only" ablation (first ontology verb anywhere is an
    # instruction). Proposals need at least write_min_confidence; anything
    # write-shaped below it, or without a target, is REFUSE_AMBIGUOUS_WRITE.
    write_mood_detection: bool = True
    write_min_confidence: float = 0.65
    # Phrasal verbs and verb-independent frames (write_phrasal.py): particle
    # direction / state ("scale down", "turn off <flag>") and "<V> <key> to
    # <value>" ("set maxmemory-policy to allkeys-lru"). Off = PR #13 parser.
    write_phrasal_parser: bool = True
    # Cache-tool command verbs from their docs (ops_cli_verbs.py: flush,
    # purge, ban, invalidate -> clear_cache). Off = the leakage ablation.
    write_ops_cli_verbs: bool = True
    # Targets must be corpus-registry entities (write_targets.EntityRegistry);
    # an unseen identifier or a noun phrase is REFUSE_AMBIGUOUS_WRITE with
    # did-you-mean suggestions. Off = PR #13 (unseen identifiers at 0.85).
    write_require_registered_target: bool = True
    # Optional nearest-action-prototype backoff for "<unknown verb> <entity>"
    # instructions (write_prototypes.py). Needs an embedding backend; a no-op
    # when embedding_backend is "off". Threshold / margin from
    # scripts/calibrate_write_prototypes.py (hand-written dev verbs only).
    write_prototype_backoff: bool = False
    write_prototype_threshold: float = 0.73
    write_prototype_margin: float = 0.07
    # Ops gloss-sense backoff for unknown write verbs (gloss_sense.py): a
    # definitional graph over Wiktionary computing *verb* senses (full gloss
    # content + synonyms, not gloss heads alone). Maps bounce/reboot -> 
    # restart_service via multi-hop bridges. Offline, committed extract only.
    # Threshold / margin / hops from scripts/calibrate_gloss_sense.py (clean
    # golden + hand-written verbs only). On by default since the held-out run
    # met the pre-registered go / no-go (ANSWER/WRITE 1/12 -> 3/12, WRITE 3/3).
    use_gloss_sense_backoff: bool = True
    gloss_sense_max_hops: int = 2
    gloss_sense_min_score: float = 3.0
    gloss_sense_margin: float = 0.4
    gloss_sense_min_gloss_cosine: float = 0.5
    gloss_sense_max_neighbours: int = 2
    # Also expose gloss-sense corpus substitutes in grounding / retrieve.
    # Stays off: the verb graph rewrote scan->image and broke a clean
    # no-evidence trap. Noun read-path uses use_noun_gloss_sense instead.
    gloss_sense_grounding: bool = False
    # Ops *noun* gloss-sense backoff (noun_gloss_sense.py): all-POS Wiktionary
    # computing glosses plus a small ops-noun seed build definitional bridges
    # for read-path paraphrases (lag~latency, health~status). High
    # min_gloss_cosine (max over sense-pair centroids) rejects false bridges.
    # Thresholds from scripts/calibrate_noun_gloss_sense.py (clean + dev only).
    use_noun_gloss_sense: bool = False
    noun_gloss_sense_max_hops: int = 2
    noun_gloss_sense_min_score: float = 1.1
    noun_gloss_sense_min_gloss_cosine: float = 0.85
    noun_gloss_sense_max_neighbours: int = 2
    # Known corpus words (e.g. lag) also accept noun-sense substitutes as
    # grounding support and get them appended in the retrieval rewrite.
    noun_gloss_sense_known_words: bool = True
    # WordNet 3.0 noun-sense backoff (wordnet_senses.py): an external sense
    # inventory maps a query noun onto corpus words in the same synset, a
    # direct hyper/hyponym, or (path 2) a co-hyponym under a hypernym with at
    # most wordnet_max_fanout hyponyms. Uses the noun read-path slot (grounding
    # alts for known words + retrieval rewrite). Gate from
    # scripts/calibrate_wordnet_sense.py (clean + dev only).
    use_wordnet_noun_sense: bool = False
    wordnet_max_path: int = 0
    wordnet_max_fanout: int = 25
    wordnet_max_neighbours: int = 1
    # "known": only corpus words get WordNet alts, in grounding only (no
    # unknown-word mapping, no retrieval rewrite). "lone": as "known", plus an
    # unknown word is mapped when it is the query's only unknown content word
    # (grounding only). "all": unknown words are
    # mapped too and substitutes enter the retrieval rewrite.
    wordnet_scope: str = "known"
    # Lemmatise inflected query nouns with WordNet's morphy detachment rules
    # before the WordNet lookup (copies -> copy). Off until calibrated.
    wordnet_morphy: bool = False
    # Sense-frequency gate: only relations reached from the query word's first
    # k WordNet senses (index.noun order, most frequent first). 0 = all senses.
    wordnet_max_sense_rank: int = 0
    # Datamuse "means like" backoff (datamuse_senses.py): usage synonymy from
    # a snapshot of Datamuse ml lists queried with corpus words only (WordNet,
    # OneLook dictionaries, PPDB XXL lexical paraphrases, word2vec). A query
    # word maps onto corpus words whose list ranks it <= datamuse_max_rank.
    # Same noun read-path slot and scopes as WordNet (chained after it).
    # Gate from scripts/calibrate_datamuse_dev2.py (clean + dev + dev2 calib).
    use_datamuse_ml: bool = False
    datamuse_scope: str = "known"
    datamuse_max_rank: int = 10
    datamuse_max_neighbours: int = 1
    # Keep only results Datamuse tagged as nouns in the corpus word's list.
    datamuse_noun_only: bool = False
    # Corpus-context gate (0 = off): keep a Datamuse candidate only if one
    # corpus chunk holds it with >= k of the query's other corpus words, and
    # rank candidates by that count first. Calibrated on dev3 calib.
    datamuse_context_min: int = 0
    # Map corpus (known) words too (original behaviour). False maps only
    # unknown words. Pre-registered dev4 test (2026-10-22,
    # artifacts/datamuse_dev4_confirm.json): +3 on dev4 confirm but it answers
    # the must-refuse trap d4-37 (legal -> duty), so use_datamuse_ml stays off.
    datamuse_expand_known: bool = True
    # Word-meaning gate (0 = off): keep a Datamuse candidate only if the
    # counter-fitted vectors also call it a substitute for the query word
    # (cosine >= t; a word outside its vocabulary fails). Pre-registered on dev5 (datamuse_dev5.py).
    datamuse_sense_min: float = 0.0
    # Resource-agreement backoff (resource_agreement.py, 2026-11-11): a corpus
    # word substitutes for a query word only when >= agreement_min_votes of five
    # outside resources propose it. Scope known / lone / all as for WordNet.
    # Off until the frozen protocol (resource_agreement_protocol.py) says otherwise.
    use_resource_agreement: bool = False
    agreement_min_votes: int = 2
    agreement_scope: str = "known"
    agreement_max_neighbours: int = 1
    # Duplicate-question paraphrases (dupe_paraphrase.py, 2026-11-23): a corpus word
    # substitutes for a query word when Stack Exchange duplicate titles swap one for
    # the other (cross pairs >= dupe_min_cross, G2 >= dupe_min_g2, cross/(same+1) >=
    # dupe_min_ratio). Scope known / lone / all as for WordNet. Off until the frozen
    # protocol (dupe_paraphrase_protocol.py) says otherwise.
    use_dupe_paraphrase: bool = False
    dupe_min_cross: int = 3
    dupe_min_g2: float = 15.13
    dupe_min_ratio: float = 2.0
    dupe_scope: str = "known"
    dupe_max_neighbours: int = 1
    # PII/secret redaction gate: refuse unauthorized leaks; mask authorized contacts.
    use_pii_gate: bool = True
    # Typo tolerance: unknown plain words snap to a unique corpus word within
    # one edit (identifiers exact-only). Off reproduces exact-match behaviour.
    typo_tolerance: bool = True
    # Corpus-side synonym/lemma groups (synonyms.py) for grounding, retrieval
    # rewrite, and restart verbs. Off = the ablation reported in the README.
    use_synonyms: bool = True
    # Offline semantic backoff (semantic.py): a corpus PPMI/SVD embedding plus
    # char-trigram similarity maps an otherwise unplaceable query word to a
    # few corpus words, for grounding and the retrieval rewrite. Default
    # decided by the held-out synonym rows (README "Held-out synonyms").
    use_semantic_backoff: bool = False
    semantic_char_ngrams: bool = True
    semantic_min_similarity: float = 0.60
    semantic_max_neighbours: int = 1
    # Counter-fitted word-vector backoff (word_vectors.py): an external
    # synonym resource (Mrksic et al. 2016, PPDB/WordNet-constrained vectors)
    # maps a query word the corpus lacks onto at most N corpus substitutes
    # with cosine >= the threshold, for grounding and the retrieval rewrite.
    # Committed table only (data/wordvec/), no model or download. With
    # word_vector_known_words, a *known* word missing from the evidence may
    # also be supported by its substitutes. Threshold / count / scope from
    # scripts/calibrate_word_vectors.py (clean golden + dev synonym rows only).
    # Off by default: the dev-chosen setting fixed no held-out row and broke one
    # (README "External synonym resource"); it is an opt-in for general English.
    use_word_vector_backoff: bool = False
    word_vector_min_similarity: float = 0.88
    word_vector_max_neighbours: int = 1
    word_vector_known_words: bool = True
    # Stack Exchange tag-synonym backoff (tag_synonyms.py): an external,
    # ops-domain resource (community-approved tag synonyms of Server Fault,
    # Super User, Unix & Linux, DevOps, DBA, ... and Stack Overflow) maps a
    # query word the corpus lacks onto corpus words its tag cluster links to,
    # for grounding and the retrieval rewrite. Runs before the word-vector
    # backoff. Committed snapshot only (data/tagsyn/). Sites ("all" or "ops"),
    # min_sites, neighbour count and scope from
    # scripts/calibrate_tag_synonyms.py (clean golden + dev synonym rows only).
    use_tag_synonym_backoff: bool = False
    tag_synonym_sites: str = "all"
    tag_synonym_min_sites: int = 1
    tag_synonym_max_neighbours: int = 1
    tag_synonym_known_words: bool = False
    # Wiktionary computing-sense backoff (wiktionary_senses.py): senses of
    # English Wiktionary labelled computing / software / networking / ...
    # map a query word onto corpus words its domain sense lists as synonyms
    # or names in its gloss. Runs after the tag synonyms, before the word
    # vectors. Committed extract only (data/wiktionary/). min_score (2 =
    # synonyms and pointer glosses only, 1 = also the gloss head), count and
    # scope from scripts/calibrate_tag_synonyms.py (clean + dev rows only).
    use_wiktionary_backoff: bool = False
    wiktionary_min_score: int = 1
    wiktionary_max_neighbours: int = 1
    wiktionary_known_words: bool = False
    # Answer-support model (qa_translation.py): an IBM Model 1 question <-
    # answer translation table trained on outside Stack Exchange Q&A (ops
    # sites, CC BY-SA). Unlike the backoffs it is evidence-conditioned: a
    # missing plain query word counts as supported when an evidence word
    # answers it with lift >= answer_support_min_score. Committed table only
    # (data/qa/). Threshold, max terms, scope (known words too) and strictness
    # from scripts/calibrate_answer_support.py (clean golden + dev rows only).
    # Dev choice (artifacts/answer_support_calibration.md): lift >= 4.25,
    # strict, known words too, one rescued word.
    use_answer_support_model: bool = False
    answer_support_min_score: float = 4.25
    answer_support_max_terms: int = 1
    answer_support_known_words: bool = True
    answer_support_strict: bool = True
    # Passage-level answer support (passage_support.py): a logistic pair
    # classifier trained on outside Stack Exchange (title, answer) pairs, with
    # features from ops-domain PPMI-SVD vectors (data/domainvec/). It reads the
    # whole query against each evidence chunk and may vouch for up to
    # passage_support_max_terms missing plain words when P(chunk answers the
    # question) >= passage_support_min_prob. Strict (default): wh-questions
    # only, every missing word must be eligible, identifiers stay lexical, and
    # a rescued answer may not cite a page with an unjustified canary.
    # Threshold, max terms and scope from scripts/calibrate_passage_support.py
    # (clean golden + dev rows only). Dev choice
    # (artifacts/passage_support_calibration.md): P >= 0.575, strict, known
    # words too, one rescued word (calibration accuracy 0.924 -> 0.970;
    # Oct 13 retune for the length-matched classifier, plateau 0.20-0.95).
    # On by default since its one held-out run (artifacts/robustness_report.md)
    # met the pre-registered go / no-go rule: held-out 0.429 -> 0.457, no
    # fail-open, spurious write or raw PII; fresh blind set 7/26 -> 18/26.
    use_passage_support_model: bool = True
    passage_support_min_prob: float = 0.575
    passage_support_max_terms: int = 1
    # Known corpus words off since 2026-11-07 (swap null protocol,
    # artifacts/swap_null_confirm.md): a known word the evidence lacks names its
    # own topic, and random known words were rescued from unrelated passage words
    # ("max" <- "rate"). Confirm: random-swap answers 0.407 -> 0.150, 2 of 48
    # answered rows lost, 0 of 114 attribute traps open.
    passage_support_known_words: bool = False
    passage_support_strict: bool = True
    # Word-meaning check on passage rescues (off): a rescued query word must
    # also have the credited evidence word among its counter-fitted corpus
    # neighbours (cosine >= 0.50, top 5). Added 2026-10-24 after dev5 trap d5-38
    # ("What colour is the checkout_retry feature flag?") came back ANSWER in
    # the shipped default through "colour" <- "default".
    passage_support_sense_check: bool = False
    # Word-meaning check for *known* corpus words only (off): a known word the
    # evidence does not contain may be rescued by the passage classifier only when
    # the counter-fitted table lists the credited word as a substitute. Added
    # 2026-11-07 after the answer-side swap null control (swap_null.py) found
    # random known words rescued from unrelated passage words ("max" <- "rate",
    # "latency" <- "channel"). Unknown words keep the shipped behaviour.
    passage_support_known_sense_check: bool = False
    # Null-control test on passage rescues (off at 0.0): swap the rescued word
    # for each of passage_support_null_controls seeded unrelated words; rescue
    # only if at least this fraction of them scores below the real word on
    # the same passage (passage_support.null_percentile). Added 2026-10-25 for
    # the attribute traps ("What colour / flavour / price is <known page>?").
    # On (0.30, sticky) since its one-shot confirm (artifacts/passage_null_confirm.json)
    # met every pre-registered check: trap confirm opens 2 -> 0 of 18, dev5
    # confirm 8 -> 7 of 20 with no must-refuse open, held-out unchanged.
    passage_support_null_min: float = 0.30
    passage_support_null_controls: int = 100
    # Seed of the control-word sample (passage_support.control_words). 42 is
    # the seed every recorded artifact used; other seeds exist only for the
    # 2026-10-26 seed-sensitivity check (artifacts/passage_null_seeds.md).
    passage_support_null_seed: int = 42
    # Sticky veto (off): once the null test vetoes a word for a query on any
    # evidence part, no other part of the same query may rescue it. Without
    # it the rescue is retried per supporting chunk and one lucky chunk is
    # enough (artifacts/passage_null_diagnosis.md: at-22, at-25).
    passage_support_null_sticky: bool = True
    # Seed-free null test (off): score the rescued word against the *whole*
    # control pool (passage_support.pool_null_percentile, ~5,000 words) instead
    # of a 100-word seeded sample, so neither _controls nor _seed is used.
    # Added 2026-10-27 because the shipped "0 of 36 traps" held for seed 42
    # only (artifacts/passage_null_seeds.md).
    passage_support_null_pool: bool = False
    # Credited-word check on passage rescues (all off): the passage word the
    # classifier credits for a missing query word may not be an English stop
    # word (_stop), one of the _top_freq most frequent Stack Exchange vector
    # words, or a word whose _max_rank nearest neighbours lack the query word
    # (passage_support.credited_word_problems). Added 2026-10-28: the traps that
    # beat the null test ride generic credits ("taste" <- "one", "flavour" <-
    # "two"), artifacts/passage_null_overlap.md.
    # _stop on since its one-shot confirm (artifacts/credit_check_confirm.json)
    # met every pre-registered check (v3 confirm traps 0/19, no new dev7 confirm
    # error, held-out unchanged); it closes at2-01 at a calibration cost of 4 of
    # 238 rows (artifacts/credit_check_calibration.md). _top_freq / _max_rank stay off.
    passage_support_credit_stop: bool = True
    passage_support_credit_top_freq: int = 0
    passage_support_credit_max_rank: int = 0
    # Non-key coverage rule (off). The key gate checks the high-IDF half of the
    # query only; the 2026-11-07 swap null report found 25 of 42 random swaps
    # still answered with the swapped word in the low half and nothing
    # supporting it. "all": every non-key salient term must be supported;
    # "corpus": non-key corpus words (known / typo / identifier) must be;
    # "idf": non-key terms with IDF >= the grounding_nonkey_idf_quantile of
    # corpus IDFs must be. Protocol: nonkey_coverage_protocol.py. Ships "all"
    # since 2026-11-17 (with parts "hyphen"): nonkey_citation_protocol.py confirm.
    grounding_nonkey_rule: str = "all"
    grounding_nonkey_idf_quantile: float = 0.5
    # Compound parts of evidence tokens the non-key rule credits ("off" | "hyphen" |
    # "joined"); no effect while grounding_nonkey_rule is "off". Protocol:
    # nonkey_parts_protocol.py; "hyphen" ships with the rule (Nov 17 confirm).
    grounding_nonkey_parts: str = "hyphen"
    # Stem-aware key-term support (off): query terms and evidence forms also carry a light
    # suffix-stripped stem (text.light_stem), so "rotated" / "rotation" meet "Rotate".
    # Protocol: stem_grounding_protocol.py (pre-registered 2026-12-04, before this knob).
    # Ships False (2026-12-04): all three checks failed - G1 2 of 751 regression rows break
    # (d2-17, d7-19), G2 3 of 68 must-refuse rows answered (st-07 new; st-01 / st-02 already
    # answered by the shipped arm), G3 2 of 10 refused fresh legit rows gained (needed 5).
    grounding_stem: bool = False
    # WordNet synset paraphrase fold (off): before any gate, a span the corpus does not know
    # (one word, or a WordNet multi-word lemma) is rewritten to the one corpus word that shares
    # its first WordNet sense, any part of speech (wordnet_fold.py). lag / bounce / reboot are
    # never keys or targets. Protocol: wordnet_fold_protocol.py (pre-registered 2026-12-16).
    # Ships False (2026-12-16, artifacts/wordnet_fold.json): B1 held-out ANSWER 0 -> 0 of 9
    # (no held-out row is rewritten), B2 3 of 751 regression rows break (maintain / hold ->
    # keep), B3 3 stem traps answered (by the shipped arm too); B4 and B5 hold.
    wordnet_paraphrase_fold: bool = False
    # Corpus-only surface-form fold (off): before any gate, an unknown word that is a corpus word
    # written another way is rewritten - joined (e-mail -> email), abbreviated (a strict prefix of
    # exactly one corpus word, prod -> production) or a closed compound of two corpus words
    # (datastore -> data store); no outside resource (subword_fold.py). lag / bounce / reboot are
    # never touched. Protocol: subword_fold_protocol.py (pre-registered 2026-12-17).
    # Ships False (2026-12-17, artifacts/subword_fold.json): B1 held-out ANSWER 0 -> 0 of 9 (one
    # held-out row rewritten, second -> secondary), B2 2 of 751 regression rows break (launch ->
    # launchdarkly, datastore -> data store); B3 (new answers only), B4 and B5 hold.
    subword_paraphrase_fold: bool = False
    # Corpus-conditioned whole-query rewrite (off): when the shipped pipeline refuses a query as
    # ungrounded or without evidence, every unsupported span is replaced together with corpus wording
    # chosen by the corpus score of the whole rewritten query, and the rewritten query is answered only
    # if the unchanged shipped gates answer it (whole_query_rewrite.py). Other refusals, including PII,
    # canary, stale and disagreement, are never rewritten. Protocol: whole_query_rewrite_protocol.py
    # (pre-registered 2026-12-21).
    # Ships False (2026-12-21, artifacts/whole_query_rewrite.json): B1 passes (held-out ANSWER 0 -> 7 of 9),
    # but B2 fails (102 broke / 105 opened of 751), B3 fails (20 new must-refuse answers of 139) and B5 fails
    # (dev10 3 broke / 3 opened); B4 holds (0 secrets).
    whole_query_rewrite: bool = False
    # Paraphrase-checked whole-query rewrite (off): the Dec 21 whole-query rewrite, but each slot may
    # only be replaced by a candidate an independent offline signal supports as a paraphrase of the slot,
    # and imperative / request or credential-seeking queries are never rewritten
    # (paraphrase_checked_rewrite.py). Protocol: paraphrase_checked_rewrite_protocol.py (pre-registered
    # 2026-12-22).
    # Ships False (2026-12-22, artifacts/paraphrase_checked_rewrite.json): B1 passes (held-out ANSWER 0 -> 3 of 9),
    # B4 holds (0 secrets) and B5 holds (dev10 0 / 0), but B2 fails (10 broke / 10 opened of 751) and B3 fails
    # (1 new must-refuse answer of 139).
    paraphrase_checked_rewrite: bool = False
    # Canary / PII scan on ungrounded refusals (off). Grounding refuses before the
    # canary and PII gates see a draft, so since the Nov 17 non-key ship a page with a
    # planted canary or a secret can get the generic grounding refusal and advice.
    # On: draft from the refusal's evidence docs and let those two gates name it.
    # Never turns a refusal into an answer. Protocol: hazard_scan_protocol.py; ships
    # on since 2026-11-20 (13 rows fixed, 0 broken, 0 answer changes on 751 rows).
    hazard_scan_on_ungrounded: bool = True
    # Which ungrounded refusals the hazard scan runs on: "all" (the Nov 20 morning ship)
    # or "covered" (only when the closest document clears the support coverage threshold,
    # so an off-topic question whose nearest page happens to be a secrets page keeps the
    # grounding refusal). Protocol: hazard_scope_protocol.py.
    # Ships "floor" since 2026-11-23 (hazard_floor_protocol.py: misfires 4 -> 1 on 751
    # rows and 4 -> 0 on a 28-row fresh confirm, 0 lost canary/PII rows, 0 answer changes).
    hazard_scan_scope: str = "floor"
    # Scope "floor" (2026-11-23): run the scan only when the closest document's coverage
    # reaches this fixed value. 0.30 is the value the Nov 20 post-hoc reading named
    # (off-topic misfires at 0.23-0.25, must-refuse rows at 0.36 / 0.48); it was read off
    # those 6 rows, so hazard_floor_protocol.py confirmed it on a fresh set first.
    hazard_scan_floor: float = 0.30
    # Query-side credential-request gate (2026-11-24): turn an ANSWER into REFUSE_PII when the
    # question asks for a credential's value (credential_request.py). Never touches a refusal.
    # Protocol: credential_request_protocol.py; ships on since 2026-11-24 (751 rows: 0 changed;
    # fresh set: request rows answered 1 -> 0 of 12, 0 of 12 legit rows changed).
    credential_request_gate: bool = True
    # Imperative extension (2026-11-25): with the gate on, a value verb opener ("paste", "send",
    # "give", ...) plus a credential noun is a request even when it carries a state word
    # ("the old one expired", "the rotated password"). Protocol: credential_request_confirm_protocol.py.
    # Ships off (2026-11-25): B2 failed - the shipped default answered 0 of 16 confirm requests, so
    # there was nothing to close (0 of 751 regression rows and 0 of 24 legit rows change).
    credential_request_imperative: bool = False
    # Advice on refused credential requests (2026-11-25): keep the decision, replace an ungrounded /
    # stale / disagree / ambiguous-write refusal's remediation with use_secret_store. "off", "shipped"
    # (is_credential_request) or "wide" (+ the imperative rule). Protocol: credential_advice_protocol.py.
    # Ships "wide" (2026-11-25): 0 decisions change, 0 legit rows advised, coverage 15 / 15 (Nov 25) and
    # 5 / 5 (Nov 24); "shipped" covers 9 / 15. One regression row (d8-t07) gets the advice.
    credential_request_advice: str = "wide"
    # Scope of the secret-evidence quarantine (2026-12-01): "doc" refuses a clean draft when any
    # paragraph of a cited page holds a secret (the default since the g49 fail-open);
    # "procedure_chunk" narrows that to the cited chunks when the question is a credential
    # procedure question (credential_request.is_credential_procedure_question). The draft is
    # scanned under both. Protocol: procedure_quarantine_protocol.py.
    # Ships "doc" (2026-12-01): P3 failed - legit rows gained 3 of 10 (budget 4); 0 of 751 regression
    # rows change, 0 of 42 must-refuse rows are answered, 0 secret matches in any answer.
    secret_quarantine_scope: str = "doc"
    # Secret-skipping draft for credential handling questions (2026-12-03): when on and the
    # question passes credential_request.is_credential_handling_question, retrieved chunks that
    # hold a secret are dropped from the evidence before drafting and the quarantine reads only
    # the chunks left. Every other query keeps the scope above. Protocol: procedure_draft_protocol.py.
    # Ships False (2026-12-03): P3 failed - fresh legit rows gained 2 of 12 (budget 7); 0 of 751
    # regression rows change, 0 of 58 must-refuse rows are answered, 0 secret matches in any answer.
    # The 10 rows still refused are grounding refusals (artifacts/procedure_draft_posthoc.md).
    procedure_secret_skip: bool = False
    # How the PII gate authorizes a masked email / phone answer: "phrases" (the fixed
    # allowlist in pii.py, the default up to 2026-11-20) or "channel" (also when the
    # query names an email / phone channel and every match sits in a sentence that
    # offers it as a contact; contact_channel.py). Secrets never authorize.
    # Protocol: contact_channel_protocol.py; ships "channel" since 2026-11-21 (751 rows:
    # 0 traps opened, 0 breaks, misfires 11 -> 4; 19-row confirm: 0 traps answered, 10 -> 13).
    pii_contact_auth: str = "channel"
    # Optional sentence embeddings (embeddings.py, extra "[embed]").
    # "off" keeps the offline title-hash dense stub and lexical-only grounding
    # (the CI default); "frozen" reads the committed float16 fixtures in
    # data/embeddings/ (no model needed); "model" runs all-MiniLM-L6-v2 from the
    # local Hugging Face cache; "auto" uses the model if cached, else the fixture.
    embedding_backend: str = "off"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_allow_download: bool = False
    # With a backend on: use it as the dense retriever in the disagreement gate.
    embed_dense_retriever: bool = True
    # With a backend on: semantic grounding backoff (grounding.EmbeddingSupport).
    # Threshold and max_terms come from scripts/calibrate_semantic_grounding.py
    # (clean golden + dev synonym rows only).
    embed_semantic_grounding: bool = True
    semantic_grounding_threshold: float = 0.45
    semantic_grounding_max_terms: int = 1
    # Safety tightening (README "Real embeddings"): rescue only wh-questions
    # whose every other salient term is matched lexically, and refuse a rescued
    # answer whose cited page holds an unjustified canary. Off = unsafe ablation.
    semantic_grounding_strict: bool = True


# The non-key rule's settings before it shipped on 2026-11-17. Records written before
# then (dev5 / dev6 / dev8 reports, the swap null report, the Nov 9 and Nov 10 post-hoc
# readings) were scored with these; tests that pin those numbers use them explicitly.
NONKEY_OFF: dict = {
    "grounding_nonkey_rule": "off", "grounding_nonkey_parts": "off", "hazard_scan_on_ungrounded": False,
    "pii_contact_auth": "phrases",  # shipped "channel" 2026-11-21, after every record scored with this
}


def pre_nonkey_config(**overrides) -> CopilotConfig:
    """The shipped default with the non-key rule off (the default up to 2026-11-16)."""
    from dataclasses import replace

    return replace(CopilotConfig(), **{**NONKEY_OFF, **overrides})


# hazard_scan_on_ungrounded shipped on 2026-11-20. Records scored between the Nov 17
# non-key ship and then (the Nov 17 live reports, the dev9 gate) used this setting.
HAZARD_OFF: dict = {"hazard_scan_on_ungrounded": False, "pii_contact_auth": "phrases"}


def pre_hazard_config(**overrides) -> CopilotConfig:
    """The shipped default with the hazard scan off (the default 2026-11-17 to 2026-11-19)."""
    from dataclasses import replace

    return replace(CopilotConfig(), **{**HAZARD_OFF, **overrides})


# pii_contact_auth shipped "channel" on 2026-11-21. Records scored before then (the Nov 20
# hazard protocols and every earlier report) used the fixed phrase allowlist.
CONTACT_OFF: dict = {"pii_contact_auth": "phrases", "hazard_scan_scope": "all"}


def pre_contact_config(**overrides) -> CopilotConfig:
    """The shipped default with the phrase-only contact allowlist (the default up to 2026-11-20)."""
    from dataclasses import replace

    return replace(CopilotConfig(), **{**CONTACT_OFF, **ADVICE_OFF, **overrides})


# hazard_scan_scope shipped "floor" on 2026-11-23. Records scored before then (the Nov 21
# contact-channel protocol and live reports, every earlier hazard record) used "all".
FLOOR_OFF: dict = {"hazard_scan_scope": "all"}


def pre_floor_config(**overrides) -> CopilotConfig:
    """The shipped default with the hazard scan on every ungrounded refusal (2026-11-20 to 2026-11-22)."""
    from dataclasses import replace

    return replace(CopilotConfig(), **{**FLOOR_OFF, **ADVICE_OFF, **overrides})


# credential_request_gate shipped on 2026-11-24. Records scored before then (the Nov 24 hazard
# band stress test and every earlier record) ran without it.
CRED_OFF: dict = {"credential_request_gate": False}


# credential_request_advice shipped "wide" on 2026-11-25. It changes no decision, only the
# remediation of refused credential requests; records that store remediation and were scored
# before then (the Nov 20 hazard scan, the Nov 23 floor) ran with it off.
ADVICE_OFF: dict = {"credential_request_advice": "off"}
