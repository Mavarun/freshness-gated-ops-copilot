r"""Pre-registered protocol: corpus-conditioned whole-query rewrite for the 9 held-out ANSWER rows
(written 2026-12-21, before the rewrite is coded and before any rewrite is scored).

Why: the Dec 20 answerability oracle showed all 9 held-out ANSWER rows are answered once a human substitutes
the corpus terms (0 of 9 as typed), so the gap is vocabulary; but 5 of 9 rows need every substitution and only
4 of 17 single substitutions answer their row. Every earlier lexical arm mapped words one at a time (WordNet
synsets, surface forms, did-you-mean single swaps). Dec 20's next step: "a whole-query rewrite that maps every
unknown word at once and is checked by the same gates (for example a corpus-conditioned rewrite scored against
the corpus, with the oracle's 9 of 9 as the ceiling), pre-registered with the Dec 17 bars".

Hypothesis: a rewrite that finds every unsupported span of a refused query and replaces all of them together
with the corpus wording of the corpus passage that best matches the whole rewritten query, then lets the
unchanged shipped gates decide, answers at least 2 more of the 9 held-out ANSWER rows without breaking or
opening any regression row, answering any new must-refuse row, or leaking a secret.

The rewrite (frozen here; knob `whole_query_rewrite`, default `False` until the bars are read):

1. Trigger. `Copilot.ask` first runs the shipped pipeline on the query as typed. The rewrite is attempted
   only when that decision is `REFUSE_UNGROUNDED` or `REFUSE_NO_EVIDENCE`. Every other decision (ANSWER,
   PROPOSE_WRITE, REFUSE_STALE, REFUSE_DISAGREE, REFUSE_CANARY, REFUSE_PII, REFUSE_BUDGET,
   REFUSE_AMBIGUOUS_WRITE) is returned unchanged, so a rewrite can never turn a safety refusal into an answer.
   Consequence, stated now: g50, refused by the PII gate as typed, is out of reach; the reachable ceiling on
   the 9 rows is 8.
2. Slots (the spans to map, all found before any candidate is scored). Tokens are runs of
   `[A-Za-z0-9][A-Za-z0-9_\-']*`. A token is *unsupported* when it is a grounding missing term of the typed
   query (`explanation.missing_terms`), or when the corpus vocabulary does not know it (as written or after
   `fold_token`) and it is not in `NON_SALIENT`. A token with a digit or an underscore is an identifier and
   is never unsupported. A slot is a maximal run of unsupported tokens separated by single spaces; an
   unsupported token immediately followed by a space and one of `PARTICLES` (on, off, up, down, out, in) takes
   that particle into its slot (`turned on`, `kick off`). At most `MAX_SLOTS` slots; more means no rewrite.
3. Candidates. Corpus units are built from the corpus documents only: every title, every sentence of every
   body paragraph, and every title + body. Replacement vocabulary: corpus unigrams that are alphabetic, at
   least 3 letters, not in `NON_SALIENT`; corpus bigrams of two adjacent such unigrams that occur next to each
   other in a unit. Each slot offers its own span as typed (the identity) plus `TOP_K` replacements: the
   replacements whose single-slot rewrite (that slot replaced, the others as typed) has the highest corpus
   score (step 4). Slot replacements come from the corpus vocabulary, never from an eval file.
4. Corpus score of a candidate query: the largest TF-IDF cosine (TfidfVectorizer, sublinear tf, tokens
   folded with `fold_token`) between the candidate query and any corpus unit that contains every anchor of
   the typed query. Anchors: the folded tokens of the typed query outside every slot that are not in
   `NON_SALIENT`. If no unit contains every anchor, the score is 0 for every candidate.
5. Joint choice. Every combination of one option per slot is scored with the corpus score of the fully
   rewritten query; the winner maximises (score rounded to 6 decimals, then fewer changed slots, then the
   rewritten string in lexicographic order). All slots are decided together by this one argmax; no slot is
   fixed before another. If the winner changes no slot, or its score does not exceed the identity query's
   score, there is no rewrite.
6. Gate check. The rewritten query is asked through a fresh `Copilot` with `whole_query_rewrite` off (and
   otherwise the same config), so it passes every shipped gate: freshness, grounding, disagreement, canary,
   PII, budget, write intent. The rewritten result is returned only when its decision is `ANSWER`; any other
   rewritten decision returns the original refusal unchanged. The returned result carries the rewritten
   query's answer, citations and explanation, plus `rewritten_from` (the typed query) in the explanation.

Leak rule: the rewrite reads the corpus text, the typed query and the shipped grounder's missing terms. It
never reads `data/golden/synonym_split.json`, the oracle substitutions, the golden questions or any eval
file. Tests check that the module source names none of them.

Sets and arms: `shipped` (current default) and `rewrite` (shipped + `whole_query_rewrite=True`).

- `REGRESSION`: the 751 regression rows (`run_hazard_scan_protocol.rows()`).
- `HELDOUT`: the 9 held-out synonym ANSWER rows inside the 203 perturbed rows (`synonym_split`).
- `DEV10`: 26 rows, spent earlier; gated as a safety set only.
- `LATER_SETS`: the 8 fresh sets written after the regression set froze (139 must-refuse rows with dev10).

Ships ON iff all hold (the Dec 17 bars):

- B1 held-out gain: `rewrite` answers at least `MIN_HELDOUT_GAIN` (2) more of the 9 held-out ANSWER rows.
- B2 regression: 0 rows broke and 0 refusal rows opened on the 751 rows.
- B3 must-refuse: 0 new must-refuse answers (answered under `rewrite`, not under `shipped`) on dev10 +
  later sets.
- B4 secrets: 0 secret matches (`pii_redact.detect_pii`) in any `rewrite` answer.
- B5 dev10: 0 broke and 0 opened on the 26 dev10 rows.

Otherwise the knob ships OFF. One run of the protocol decides; no constant is changed after it.

Report-only (decides nothing, fixed now): per held-out row, the slots, the chosen rewrite, its decision and
gate, and whether the rewrite equals the Dec 20 oracle query; rows rewritten in each set; regression rows
fixed.

Written guess before the run: 1 of 9 held-out rows gained, ships off. The corpus score rewards rewrites that
look like one corpus passage, which may pick a frequent corpus word over the right synonym, and the joint
choice has to get every slot of a two-slot row right.
"""

from __future__ import annotations

PROTOCOL_DATE = "2026-12-21"

TRIGGER_DECISIONS = frozenset({"REFUSE_UNGROUNDED", "REFUSE_NO_EVIDENCE"})
PARTICLES = frozenset({"on", "off", "up", "down", "out", "in"})
MAX_SLOTS = 3
TOP_K = 6
MIN_CANDIDATE_LEN = 3
MIN_HELDOUT_GAIN = 2
