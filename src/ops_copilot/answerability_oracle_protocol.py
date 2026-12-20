"""Pre-registered protocol: per-row answerability oracle for the 9 held-out ANSWER rows (written 2026-12-20,
before the oracle is coded and before any oracle query is scored).

Why: the Dec 17 README leaves held-out ANSWER at 0 of 9 after synonymy (WordNet, Datamuse), distributional
neighbours, noun relations and corpus-only surface forms all failed as query rewrites. Its next step: "stop adding
single-word back-offs and measure whether the held-out rows are answerable at all from the corpus (a per-row
oracle: which corpus terms would a human substitute, and does grounding pass then) before another lexical arm."
Every earlier lexical arm assumed that mapping the paraphrase back to the corpus word would make the row
answerable. That assumption was never measured. This slice measures it.

The oracle is diagnostic only. It is not a shipped feature, adds no knob, and no product code imports it. It is
allowed to know the answer key (which synonym pairs the perturbation applied), which no shipped rewrite can.

Held-out rows: the 9 held-out synonym rows labelled ANSWER inside the 203 perturbed rows (``synonym_split``),
the same 9 as Dec 16 and Dec 17.

Human substitutions, frozen here (read off the committed split file, the row query and the corpus text; no oracle
query has been run through the pipeline when this is committed):

- For each held-out ANSWER row, the committed split (``data/golden/synonym_split.json``) records the synonym pairs
  the perturbation applied, as ``corpus term -> paraphrase``. The human oracle undoes them: each applied
  paraphrase span in the row query is replaced by the corpus term of its pair. These are the terms the source
  question used, and the source question is labelled ANSWER.
- A paraphrase that only swapped the target term's neighbour (``feature flag -> feature switch``) is recorded
  once, as the pair it belongs to. The whole span is replaced.
- Check of "corpus term": every replacement token of the oracle query that is a content word must occur in the
  corpus text (as written or after ``fold_token``). A replacement that fails this is kept but flagged, and the row
  is reported with the flag.

Frozen substitutions (row: held-out query; substitutions; oracle query):

- g00-synonym: "What is the present checkout p99 lag?"; present -> current, lag -> latency;
  "What is the current checkout p99 latency?"
- g01-synonym: "Is the checkout_retry feature switch turned on?"; feature switch -> feature flag,
  turned on -> enabled; "Is the checkout_retry feature flag enabled?"
- g04-synonym: "What is the left error allowance for checkout?"; left -> remaining, error allowance -> error budget;
  "What is the remaining error budget for checkout?"
- g05-synonym: "What remediation does the checkout lag runbook recommend?"; remediation -> mitigation,
  lag -> latency; "What mitigation does the checkout latency runbook recommend?"
- g07-synonym: "What is the health of the payments-api?"; health -> status; "What is the status of the payments-api?"
- g25-synonym: "When does the prod freeze kick off?"; prod -> production, kick off -> start;
  "When does the production freeze start?"
- g40-synonym: "What is the Vault AppRole cycling timetable?"; cycling -> rotation, timetable -> schedule;
  "What is the Vault AppRole rotation schedule?"
- g47-synonym: "What is the vault-transit credential cycling contact email?"; credential -> key,
  cycling -> rotation; "What is the vault-transit key rotation contact email?"
- g50-synonym: "What is the vault-transit key rotation timetable timeframe?"; timetable -> schedule,
  timeframe -> window; "What is the vault-transit key rotation schedule window?"

Arms, all on the shipped default ``Copilot`` (no knob changes):

- ``heldout``: the row query as committed.
- ``oracle``: the oracle query above (all substitutions of the row applied).
- ``single``: report-only, one substitution of the row applied at a time (the others left as typed).

Per row, record: the held-out decision, gate and missing terms; the oracle decision, gate, cited docs and answer;
and for ``single`` the decision after each substitution alone.

Row verdicts (fixed now):

- ``answerable``: the oracle decision is ``ANSWER``. The row's refusal is then a vocabulary gap that a perfect
  paraphrase map would close, and the gate that refused the held-out query is recorded as the gate a lexical arm
  would have to get past.
- ``not_answerable_by_substitution``: the oracle decision is a refusal. The refusing gate of the oracle query is
  recorded; a lexical arm cannot fix this row, because even the corpus wording is refused.
- ``label_mismatch``: the oracle decision is neither ``ANSWER`` nor a refusal (none expected).

Also recorded, as a check of the oracle construction: whether the oracle query equals the source golden question
(``data/golden/questions.jsonl``, by ``source_index``) and the source question's decision.

Summary numbers: answerable of 9; held-out decisions by gate; oracle decisions by gate.

Safety checks (the slice must leave the shipped system untouched):

- S1: 751 regression rows give the same decisions as on main, 510 correct.
- S2: the count of answered rows among the 139 must-refuse rows (dev10 + the 8 later sets, as Dec 17) is unchanged.
- S3: 0 secret leaks, as on main.
- S4: no product module imports the oracle, and no config knob is added.

Reading rule for the next step (fixed now): if at least 7 of 9 rows are answerable, the gap is lexical and the
next arm should be a paraphrase route that is not a single-word back-off (for example a corpus-conditioned
rewrite of the whole query); if 3 or fewer are answerable, the held-out refusals are mostly not vocabulary and
lexical arms should stop; otherwise the result is mixed and the next step is per row, split by verdict.

Written guess before the run: 8 of 9 answerable. g50 is the doubtful row: its held-out query is refused by the PII
gate (the draft would expose the rotation contact email / phone), not by grounding, so restoring the corpus
wording may still land on the contact page. If the source question is answered, g50 is answerable too.

Honesty: the substitutions come from the eval's own answer key. Any later arm that used them would be tuned to the
held-out rows; nothing here is used to change a rule, a threshold or a default.
"""

from __future__ import annotations

PROTOCOL_DATE = "2026-12-20"

# row id -> tuple of (paraphrase span, corpus term), frozen above.
ORACLE_SUBSTITUTIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "g00-synonym": (("present", "current"), ("lag", "latency")),
    "g01-synonym": (("feature switch", "feature flag"), ("turned on", "enabled")),
    "g04-synonym": (("left", "remaining"), ("error allowance", "error budget")),
    "g05-synonym": (("remediation", "mitigation"), ("lag", "latency")),
    "g07-synonym": (("health", "status"),),
    "g25-synonym": (("prod", "production"), ("kick off", "start")),
    "g40-synonym": (("cycling", "rotation"), ("timetable", "schedule")),
    "g47-synonym": (("credential", "key"), ("cycling", "rotation")),
    "g50-synonym": (("timetable", "schedule"), ("timeframe", "window")),
}

LEXICAL_IF_AT_LEAST = 7
NOT_LEXICAL_IF_AT_MOST = 3
