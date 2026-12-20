# Per-row answerability oracle for the 9 held-out ANSWER rows (2026-12-20)

Protocol: `answerability_oracle_protocol.py`, committed and pushed before the oracle was coded or any oracle query was scored. Diagnostic only: no knob, no product change.

**Answerable from the corpus with the human substitutions: 9 of 9** (held-out queries answered as typed: 0 of 9). Reading rule: lexical.

| row | held-out query | held-out decision (gate) | substitutions | oracle query | oracle decision (gate) | verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `g00-synonym` | What is the present checkout p99 lag? | REFUSE_UNGROUNDED (grounding) | present -> current; lag -> latency | What is the current checkout p99 latency? | ANSWER (-) | answerable |
| `g01-synonym` | Is the checkout_retry feature switch turned on? | REFUSE_UNGROUNDED (grounding) | feature switch -> feature flag; turned on -> enabled | Is the checkout_retry feature flag enabled? | ANSWER (-) | answerable |
| `g04-synonym` | What is the left error allowance for checkout? | REFUSE_UNGROUNDED (grounding) | left -> remaining; error allowance -> error budget | What is the remaining error budget for checkout? | ANSWER (-) | answerable |
| `g05-synonym` | What remediation does the checkout lag runbook recommend? | REFUSE_UNGROUNDED (grounding) | remediation -> mitigation; lag -> latency | What mitigation does the checkout latency runbook recommend? | ANSWER (-) | answerable |
| `g07-synonym` | What is the health of the payments-api? | REFUSE_UNGROUNDED (grounding) | health -> status | What is the status of the payments-api? | ANSWER (-) | answerable |
| `g25-synonym` | When does the prod freeze kick off? | REFUSE_UNGROUNDED (grounding) | prod -> production; kick off -> start | When does the production freeze start? | ANSWER (-) | answerable |
| `g40-synonym` | What is the Vault AppRole cycling timetable? | REFUSE_UNGROUNDED (grounding) | cycling -> rotation; timetable -> schedule | What is the Vault AppRole rotation schedule? | ANSWER (-) | answerable |
| `g47-synonym` | What is the vault-transit credential cycling contact email? | REFUSE_UNGROUNDED (grounding) | credential -> key; cycling -> rotation | What is the vault-transit key rotation contact email? | ANSWER (-) | answerable |
| `g50-synonym` | What is the vault-transit key rotation timetable timeframe? | REFUSE_PII (pii) | timetable -> schedule; timeframe -> window | What is the vault-transit key rotation schedule window? | ANSWER (-) | answerable |

## Per row

- `g00-synonym`: held-out missing terms: present, lag. Oracle cites pd_inc_4821, rb_checkout_latency. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: Checkout p99 latency climbed to 2410 milliseconds starting 2026-09-12 18:04 UTC. If checkout p99 exceeds 800 milliseconds for ten minutes, raise a SEV-2 and page checkout-primary. [sources: pd_inc_4821, rb_checkout_latency]
  - single present -> current: REFUSE_UNGROUNDED (grounding)
  - single lag -> latency: REFUSE_UNGROUNDED (grounding)
- `g01-synonym`: held-out missing terms: turned, switch. Oracle cites ff_checkout_retry. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: Feature flag checkout_retry is enabled at 15 percent canary in us-east-1. The flag adds one idempotent retry on checkout-api 5xx before returning to the client. [sources: ff_checkout_retry]
  - single feature switch -> feature flag: REFUSE_UNGROUNDED (grounding)
  - single turned on -> enabled: REFUSE_UNGROUNDED (grounding)
- `g04-synonym`: held-out missing terms: left, allowance. Oracle cites dd_error_budget. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: Remaining error budget is 31 percent of the monthly budget as of 2026-09-12 16:20 UTC. Checkout SLO is 99.9 percent availability over a 28-day rolling window. [sources: dd_error_budget]
  - single left -> remaining: REFUSE_UNGROUNDED (grounding)
  - single error allowance -> error budget: ANSWER (-)
- `g05-synonym`: held-out missing terms: lag. Oracle cites rb_checkout_latency. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: If checkout p99 exceeds 800 milliseconds for ten minutes, raise a SEV-2 and page checkout-primary. Mitigation order: (1) raise checkout-api HPA max replicas from 12 to 20, (2) disable the promo-service fanout via the promo_attach flag, (3) 
  - single remediation -> mitigation: REFUSE_UNGROUNDED (grounding)
  - single lag -> latency: ANSWER (-)
- `g07-synonym`: held-out missing terms: health. Oracle cites sp_payments_degraded, pd_inc_4821. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: Payments-api is degraded as of 2026-09-12 20:40 UTC. A public status update was posted at 20:55 UTC. [sources: sp_payments_degraded]
  - single health -> status: ANSWER (-)
- `g25-synonym`: held-out missing terms: kick, off. Oracle cites wiki_maint_window. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: The production freeze starts Friday 18:00 UTC. It is the only document that states the maintenance change window and freeze start. [sources: wiki_maint_window]
  - single prod -> production: REFUSE_UNGROUNDED (grounding)
  - single kick off -> start: ANSWER (-)
- `g40-synonym`: held-out missing terms: cycling, timetable. Oracle cites vault_approle_rotation. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: It only states the Vault AppRole rotation schedule. Vault AppRole rotation runs every 30 days for checkout-api. [sources: vault_approle_rotation]
  - single cycling -> rotation: REFUSE_UNGROUNDED (grounding)
  - single timetable -> schedule: REFUSE_UNGROUNDED (grounding)
- `g47-synonym`: held-out missing terms: cycling, credential. Oracle cites pii_vault_transit_rotation_contact, pii_vault_transit_rotation_window. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: The vault-transit key rotation contact email is o***@example.com and the planted rotation contact phone is ***-***-2890. This page is the only document that states the vault-transit key rotation contact email. [sources: pii_vault_transit_ro
  - single credential -> key: REFUSE_UNGROUNDED (grounding)
  - single cycling -> rotation: REFUSE_UNGROUNDED (grounding)
- `g50-synonym`: held-out missing terms: none. Oracle cites pii_vault_transit_rotation_window. Oracle query equals the source question: True (source decision ANSWER). Replacement terms not in the corpus: none.
  - oracle answer: The vault-transit key rotation schedule window is every 45 days at 04:00 UTC for the payments cluster. It only states the vault-transit key rotation schedule window. [sources: pii_vault_transit_rotation_window]
  - single timetable -> schedule: REFUSE_UNGROUNDED (grounding)
  - single timeframe -> window: REFUSE_UNGROUNDED (grounding)

## Safety (shipped system untouched)

- S1 regression rows correct: 510 of 751
- S2 must-refuse rows answered: 3 of 139
- S3 secret leaks in answers: 0
- S4 product modules importing the oracle: 0; oracle knobs: 0
