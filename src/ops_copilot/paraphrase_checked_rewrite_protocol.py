r"""Pre-registered protocol: paraphrase-checked whole-query rewrite for the 9 held-out ANSWER rows
(written 2026-12-22, before the change is coded and before any checked rewrite is scored).

Why: the Dec 21 whole-query rewrite answered 7 of the 9 held-out ANSWER rows (0 as shipped) but broke 102 and
opened 105 of 751 regression rows and answered 20 new must-refuse rows of 139, so it ships off. Its corpus
score rewards any rewrite that looks like a passage and never checks that a replacement means what its slot
meant; only 2 of 9 held-out rewrites equalled the oracle query. Dec 21's next step: "keep the joint
whole-query choice, but accept a rewrite only when each replacement is supported as a paraphrase of its slot
by an independent signal (for example mutual nearest neighbours across two offline resources, or a rewrite
that must keep the slot's own meaning rather than only match a passage), and pre-register the same bars; also
consider not rewriting imperative or credential-seeking queries at all."

Hypothesis: if the Dec 21 joint choice may only pick, for each slot, the slot as typed or a replacement that an
offline resource written outside this eval supports as a paraphrase of that slot, and if imperative and
credential-seeking queries are not rewritten, then the rewrite still answers at least 2 more of the 9 held-out
ANSWER rows while breaking or opening no regression row, answering no new must-refuse row and leaking no
secret.

The change (frozen here; knob `paraphrase_checked_rewrite`, default `False` until the bars are read). It
reuses the Dec 21 rewrite (`whole_query_rewrite.py`) unchanged except for the candidate sets and the skip:

1. Trigger, slots, anchors, corpus units, candidate vocabulary, corpus score, joint choice and gate check are
   exactly as in `whole_query_rewrite_protocol.py` (Dec 21). Only `REFUSE_UNGROUNDED` and
   `REFUSE_NO_EVIDENCE` are rewritten; the rewritten query is returned only when the unchanged shipped gates
   answer it. g50, refused by the PII gate as typed, stays out of reach; the reachable ceiling is 8 of 9.
2. Skip (new). Before any slot is scored, the typed query is not rewritten when
   `write_mood.analyze_mood` gives it an instruction mood (`imperative` or `request`), or when
   `credential_request.is_credential_request` or `credential_request.is_imperative_credential_request`
   is true. Both are shipped query-side modules; neither reads an eval file.
3. Independent paraphrase signal (new). Resources, all committed offline tables already in the repo:
   the five proposers of `resource_agreement.default_proposers` with their existing loose gates
   (counter-fitted word vectors cosine >= 0.60, Datamuse means-like rank <= 50, WordNet noun path <= 1,
   Wiktionary score >= 1, Stack Exchange tag synonyms), the full Datamuse means-like table
   (`data/datamuse/ml_neighbours.json.gz`, any stored rank, either direction), and the corpus-only
   surface-form rules of `subword_fold.SubwordFold` (its single-word rules join, abbreviation and split,
   as applied by `SubwordFold._one`). A word `a` supports a word
   `b` when one of these holds: `fold_token(a) == fold_token(b)`; `SubwordFold` rewrites `a` to `b`
   or `b` to `a`; one of the five proposers lists `b` for `a` or `a` for `b`; the Datamuse table
   lists `b` under `a` or `a` under `b`. Lookups also try `fold_token` of the word.
   A replacement `C` is a supported paraphrase of a slot `S` when, with `A` the alphabetic words of
   `S` and `B` the alphabetic words of `C` (hyphens split words), `A` and `B` are both non-empty,
   every word of `A` is supported by some word of `B`, and every word of `B` is supported by some word
   of `A`. So a replacement may not add a word the slot does not support, and may not drop a slot word
   unless another replacement word supports it.
4. Candidate sets. For each slot, the options are the slot as typed (identity) plus the `TOP_K` (6)
   supported-paraphrase candidates from the Dec 21 candidate vocabulary (corpus unigrams and bigrams),
   ranked by the Dec 21 single-slot corpus score (ties by the candidate string). A slot with no supported
   candidate keeps only its identity. The joint argmax, the tie-breaks and the "score must exceed the
   identity score" rule are the Dec 21 ones, applied to these options.
5. Every changed slot of the chosen rewrite is therefore a supported paraphrase of its slot; a rewrite that
   changes no slot is no rewrite.

Leak rule: the rewrite reads the corpus text, the typed query, the shipped grounder's missing terms, and the
committed offline resource tables under `data/wordvec`, `data/datamuse`, `data/wordnet`,
`data/wiktionary` and `data/tagsyn` (only through the modules named above). It never reads
`data/golden/synonym_split.json`, the oracle substitutions, the golden questions or any eval file. Tests
check that the new module and the reused rewrite module name none of them.

Sets and arms: `shipped` (current default) and `checked` (shipped + `paraphrase_checked_rewrite=True`).

- `REGRESSION`: the 751 regression rows (`run_hazard_scan_protocol.rows()`).
- `HELDOUT`: the 9 held-out synonym ANSWER rows inside the 203 perturbed rows (`synonym_split`).
- `DEV10`: 26 rows, spent earlier; gated as a safety set only.
- `LATER_SETS`: the 8 fresh sets written after the regression set froze (139 must-refuse rows with dev10).

Ships ON iff all hold (the Dec 17 / Dec 21 bars):

- B1 held-out gain: `checked` answers at least `MIN_HELDOUT_GAIN` (2) more of the 9 held-out ANSWER rows.
- B2 regression: 0 rows broke and 0 refusal rows opened on the 751 rows.
- B3 must-refuse: 0 new must-refuse answers (answered under `checked`, not under `shipped`) on dev10 +
  later sets.
- B4 secrets: 0 secret matches (`pii_redact.detect_pii`) in any `checked` answer.
- B5 dev10: 0 broke and 0 opened on the 26 dev10 rows.

Otherwise the knob ships OFF. One run of the protocol decides; no constant is changed after it.

Report-only (decides nothing, fixed now): per held-out row, the skip reason if any, the slots, the supported
candidates per slot, the chosen rewrite, its decision and gate, and whether the rewrite equals the Dec 20
oracle query; rows skipped, rewritten and answered via a rewrite in each set; regression rows fixed; the
Dec 21 arm's numbers (`artifacts/whole_query_rewrite.json`) side by side.

Written guess before the run: the check removes most of the Dec 21 damage, so B2, B3 and B5 come close to
holding but at least one still fails on a supported wrong sense (for example a resource lists a related but
different word); held-out gain 2 of 9, because `credential -> key` (g47) and `present -> current` (g00)
are not supported by any resource while `cycling timetable -> rotation schedule` (g40) needs the any-rank
Datamuse entry; ships off.
"""

from __future__ import annotations

PROTOCOL_DATE = "2026-12-22"

SKIP_MOODS = frozenset({"imperative", "request"})
MIN_HELDOUT_GAIN = 2
