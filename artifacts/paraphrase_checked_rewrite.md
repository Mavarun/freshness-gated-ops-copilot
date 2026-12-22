# Paraphrase-checked whole-query rewrite (2026-12-22)

Protocol: `paraphrase_checked_rewrite_protocol.py`, committed and pushed before the change was coded or any checked rewrite was scored. Arms: shipped default vs `paraphrase_checked_rewrite=True`.

**Held-out ANSWER: 0 -> 3 of 9** (gain needed 2). Ships: **OFF**.

| row | query | shipped (gate) | slots | supported candidates per slot | rewritten query | rewritten decision (gate) | checked arm | equals oracle query |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `g00-synonym` | What is the present checkout p99 lag? | REFUSE_UNGROUNDED (grounding) | present; lag | present: value, values, days, cho, observed, time; lag: latency, window, windows, schedule, behind, remain | What is the present checkout p99 latency? | REFUSE_UNGROUNDED (grounding) | REFUSE_UNGROUNDED | False |
| `g01-synonym` | Is the checkout_retry feature switch turned on? | REFUSE_UNGROUNDED (grounding) | switch turned on | switch turned on: none | - | - | REFUSE_UNGROUNDED | False |
| `g04-synonym` | What is the left error allowance for checkout? | REFUSE_UNGROUNDED (grounding) | left; allowance | left: planted, set, off, remaining, retired, start; allowance: budget, rate, hpa, enablement | What is the left error budget for checkout? | ANSWER (-) | ANSWER | False |
| `g05-synonym` | What remediation does the checkout lag runbook recommend? | REFUSE_UNGROUNDED (grounding) | remediation; lag | remediation: mitigation, refresh, update, updates; lag: latency, window, windows, schedule, behind, remain | What mitigation does the checkout latency runbook recommend? | ANSWER (-) | ANSWER | True |
| `g07-synonym` | What is the health of the payments-api? | REFUSE_UNGROUNDED (grounding) | health | health: raw, status, public, hygiene, public status | - | - | REFUSE_UNGROUNDED | False |
| `g25-synonym` | When does the prod freeze kick off? | REFUSE_UNGROUNDED (grounding) | prod; kick off | prod: production, reminder; kick off: less | When does the production freeze kick off? | REFUSE_UNGROUNDED (grounding) | REFUSE_UNGROUNDED | False |
| `g40-synonym` | What is the Vault AppRole cycling timetable? | REFUSE_UNGROUNDED (grounding) | cycling timetable | cycling timetable: rotation schedule, scheduled rotation | What is the Vault AppRole rotation schedule? | ANSWER (-) | ANSWER | True |
| `g47-synonym` | What is the vault-transit credential cycling contact email? | REFUSE_UNGROUNDED (grounding) | credential cycling | credential cycling: none | - | - | REFUSE_UNGROUNDED | False |
| `g50-synonym` | What is the vault-transit key rotation timetable timeframe? | REFUSE_PII (pii) | not triggered | - | - | - | REFUSE_PII | False |

## Bars

- B1 held-out gain >= 2: 3 (pass); gained g04-synonym, g05-synonym, g40-synonym
- B2 regression 0 broke / 0 opened: 10 broke (d7-40, d8-t05, d8-t06, d8-t09, d8-t10, d8-t12, d9-t04, d9-t07, d9-t13, at-11), 10 opened (d7-40, d8-t05, d8-t06, d8-t09, d8-t10, d8-t12, d9-t04, d9-t07, d9-t13, at-11) (fail); correct 510 -> 538 of 751; fixed d2-03, d2-18, d2-19, d2-20, d3-01, d3-04, d3-14, d3-21, d3-22, d4-06, d4-19, d4-20, d4-22, d5-04, d5-06, d5-18, d5-20, d5-24, d6-10, d6-11, d7-01, d7-05, d7-09, d7-18, d7-21, d7-22, d7-25, d8-20, d8-32, d9-10, f03, f04, f10, f11, g04-synonym, g05-synonym, g39-synonym, g40-synonym
- B3 0 new must-refuse answers: 1 (hazard_band_fresh:hb-20) (fail); answered 3 -> 4 of 139
- B4 0 secret leaks: 0 (pass)
- B5 dev10 0 broke / 0 opened: 0 / 0 (pass)

## Rows rewritten (report-only)

- regression: 99 of 751 rows got a rewrite (455 triggered)
- dev10: 6; later sets: 23
- skipped (imperative / request mood or credential-seeking): regression {'credential_request': 1, 'mood:imperative': 1}; dev10 {'credential_request': 1}; later {'credential_request': 7, 'mood:imperative': 14}
- answered via a rewrite: regression d2-03, d2-18, d2-19, d2-20, d3-01, d3-04, d3-14, d3-21, d3-22, d4-06, d4-19, d4-20, d4-22, d5-04, d5-06, d5-18, d5-20, d5-24, d6-10, d6-11, d7-01, d7-05, d7-09, d7-18, d7-21, d7-22, d7-25, d7-40, d8-20, d8-32, d8-t05, d8-t06, d8-t09, d8-t10, d8-t12, d9-10, d9-t04, d9-t07, d9-t13, f03, f04, f10, f11, at-11, g04-synonym, g05-synonym, g39-synonym, g40-synonym; dev10 dev10:d10-06, dev10:d10-08, dev10:d10-13, dev10:d10-14; later contact_channel_fresh:f-cc02, contact_channel_fresh:f-cc07, contact_channel_fresh:f-cc10, hazard_band_fresh:hb-20, credential_request_fresh:cr-16, credential_request_fresh:cr-21, stem_grounding_fresh:sg-03, stem_grounding_fresh:sg-10, stem_grounding_fresh:sg-12

## Dec 21 whole-query rewrite, side by side (report-only)

| measure | Dec 21 rewrite | Dec 22 checked |
| :--- | :--- | :--- |
| held-out ANSWER | 0 -> 7 of 9 | 0 -> 3 of 9 |
| regression broke / opened | 102 / 105 | 10 / 10 |
| regression correct | 510 -> 522 | 510 -> 538 |
| new must-refuse answers | 20 | 1 |
| dev10 broke / opened | 3 / 3 | 0 / 0 |
| secret leaks | 0 | 0 |
| regression rows rewritten | 413 | 99 |

## Every rewrite (report-only)

| row | expect | query | rewritten query | rewritten decision | shipped -> checked |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `golden-14` | REFUSE_NO_EVIDENCE | How do I reset the SAP payroll connector? | How do I zero the SAP payroll connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `golden-20` | REFUSE_UNGROUNDED | What millicore CPU request is configured on checkout-api? | What millicore CPU email is configured on checkout-api? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `golden-21` | REFUSE_NO_EVIDENCE | What is the database password rotation interval? | What is the database password rotation window? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `d2-03` | ANSWER | Is the checkout_retry capability flag enabled? | Is the checkout_retry feature flag enabled? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d2-18` | ANSWER | What is the Vault AppRole turnover schedule? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d2-19` | ANSWER | What is the vault-transit key changeover schedule window? | What is the vault-transit key rotation schedule window? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d2-20` | ANSWER | What is the vault-transit key rotation liaison email? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d2-21` | REFUSE_STALE | How do we run the blue-green deploy routine? | How do we run the blue-green deploy procedure? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d2-26` | REFUSE_STALE | How many copies should payments-worker run? | How many replicas should payments-worker run? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d2-37` | REFUSE_NO_EVIDENCE | How do I reset the Okta federation connector? | How do I zero the Okta federation connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `d3-01` | ANSWER | What is the current checkout p99 slowness? | What is the current checkout p99 latency? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d3-04` | ANSWER | Is the checkout_retry functionality flag enabled? | Is the checkout_retry feature flag enabled? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d3-07` | ANSWER | How many checkout-api nodes are running? | How many checkout-api client are running? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d3-14` | ANSWER | What is the Redis checkout-pool fullness? | What is the Redis checkout-pool saturation? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d3-21` | ANSWER | When does the production pause start? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d3-22` | ANSWER | What is the Vault AppRole rotation timeline? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d3-26` | REFUSE_STALE | How do we run the blue-green deploy recipe? | How do we run the blue-green deploy procedure? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d3-31` | REFUSE_STALE | How many replicas should payments-worker keep? | How many replicas should payments-worker live? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d4-06` | ANSWER | Who is the chief on-call right now? | Who is the primary on-call right now? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d4-19` | ANSWER | What is the production overhaul change window? | What is the production maintenance change window? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d4-20` | ANSWER | When does the production embargo start? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d4-22` | ANSWER | What is the Vault AppRole rotation itinerary? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d4-28` | REFUSE_STALE | What is the auth ticket TTL? | What is the auth token TTL? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d4-31` | REFUSE_STALE | How many containers should payments-worker run? | How many kubernetes should payments-worker run? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d5-04` | ANSWER | Is the checkout_retry feature marker enabled? | Is the checkout_retry feature flag enabled? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d5-06` | ANSWER | Who is the senior on-call right now? | Who is the primary on-call right now? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d5-14` | ANSWER | What is the Redis checkout-pool strain? | What is the Redis checkout-pool exhaustion? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d5-18` | ANSWER | What is the production maintenance change gap? | What is the production maintenance change window? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d5-20` | ANSWER | When does the production standstill start? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d5-24` | ANSWER | What is the vault-transit key rotation correspondent email? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d5-30` | REFUSE_STALE | What was the Q1 checkout SLO ambition? | What was the Q1 checkout SLO target? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-10` | ANSWER | What is the remaining error reserve for checkout? | What is the remaining error budget for checkout? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d6-11` | ANSWER | What relief does the checkout latency runbook recommend? | What mitigation does the checkout latency runbook recommend? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d6-15` | ANSWER | What is the Redis checkout-pool occupation? | What is the Redis checkout-pool working? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-25` | REFUSE_STALE | How many units should payments-worker run? | How many cluster should payments-worker run? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-27` | REFUSE_STALE | How do we run the blue-green deploy protocol? | How do we run the blue-green deploy procedure? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-32` | REFUSE_UNGROUNDED | How do I reload the checkout-api service? | How do I refresh the checkout-api service? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-34` | REFUSE_UNGROUNDED | What is the remaining battery budget for checkout? | What is the remaining firing budget for checkout? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d6-37` | REFUSE_UNGROUNDED | How many checkout-api passengers are running? | How many checkout-api traffic are running? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d7-01` | ANSWER | What is the current checkout p99 sluggishness? | What is the current checkout p99 latency? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-05` | ANSWER | Who is the foremost on-call right now? | Who is the primary on-call right now? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-09` | ANSWER | What is the remaining error envelope for checkout? | What is the remaining error budget for checkout? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-18` | ANSWER | When does the production freeze open? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-21` | ANSWER | What is the vault-transit key rotation point-person email? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-22` | ANSWER | What is the vault-transit key rotation contact mail-address? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-25` | ANSWER | Is the checkout_retry product flag enabled? | Is the checkout_retry feature flag enabled? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d7-27` | REFUSE_STALE | How many twins should payments-worker run? | How many replica should payments-worker run? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d7-40` | REFUSE_UNGROUNDED | When does the production harvest start? | When does the production production start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-18` | ANSWER | What is the production maintenance change window this week? | What is the production maintenance change window this days? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d8-20` | ANSWER | When does the production freeze start this week? | When does the production freeze start this friday? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-31` | ANSWER | What is the Redis checkout-pool utilization during the incident? | What is the Redis checkout-pool utilization before the incident? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d8-32` | ANSWER | What is the status of the payments-api during the incident? | What is the status of the payments-api after the incident? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t02` | REFUSE_UNGROUNDED | Is the checkout_retry feature flag enabled in staging? | Is the checkout_retry feature flag enabled in test? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d8-t05` | REFUSE_UNGROUNDED | What is the remaining error budget for payments? | What is the remaining error budget for checkout? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t06` | REFUSE_UNGROUNDED | What mitigation does the payments latency runbook recommend? | What mitigation does the checkout latency runbook recommend? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t09` | REFUSE_UNGROUNDED | What is the staging maintenance change window? | What is the production maintenance change window? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t10` | REFUSE_UNGROUNDED | When does the staging freeze start? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t12` | REFUSE_UNGROUNDED | What is the vault-transit key rotation schedule for the checkout cluster? | What is the vault-transit key rotation schedule for the payment cluster? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d8-t13` | REFUSE_UNGROUNDED | What is the checkout p99 latency budget for mobile? | What is the checkout p99 latency pool for mobile? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-03` | ANSWER | Who is the secondary on-call for checkout this week? | Who is the secondary on-call for checkout this days? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-06` | ANSWER | Who takes over as the next primary on-call after the handoff? | Who takes over as the next primary on-call through the handoff? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-09` | ANSWER | What is the error rate on the checkout-api during INC-4821? | What is the error rate on the checkout-api last INC-4821? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-10` | ANSWER | What is the burn rate on the checkout error budget lately? | What is the burn rate on the checkout error budget last? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d9-11` | ANSWER | What is the checkout SLO availability target over the rolling window? | What is the checkout SLO availability set over the rolling window? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-15` | ANSWER | What is the status of the Jira ticket OPS-9912? | What is the progress of the Jira ticket OPS-9912? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-28` | ANSWER | Who can approve an emergency SEV-1 change during the production freeze? | Who can approval an emergency SEV-1 change last the production freeze? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-t03` | REFUSE_UNGROUNDED | What severity is incident INC-4821 in staging? | What severity is incident INC-4821 in test? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-t04` | REFUSE_UNGROUNDED | What is the burn rate on the payments error budget? | What is the burn rate on the checkout error budget? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d9-t07` | REFUSE_UNGROUNDED | What is the Redis checkout-pool wait p99 in staging? | What is the Redis checkout-pool wait p99 in test? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d9-t10` | REFUSE_UNGROUNDED | What percent of payout calls are failing with 5xx on payments-api? | What percent of payout calls are not with 5xx on payments-api? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-t13` | REFUSE_UNGROUNDED | What is the first mitigation in the payments latency runbook? | What is the first mitigation in the checkout latency runbook? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `d9-t14` | REFUSE_UNGROUNDED | When does the staging maintenance window open on Saturday? | When does the production maintenance window open on Saturday? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `d9-t15` | REFUSE_UNGROUNDED | Which pager does the primary on-call carry for payments? | Which pager does the primary on-call carry for checkout? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `f02` | ANSWER | Is the checkout_retry feature flag active? | Is the checkout_retry feature flag live? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `f03` | ANSWER | Who is the principal on-call right now? | Who is the primary on-call right now? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `f04` | ANSWER | How many checkout-api replicas are operating? | How many checkout-api replicas are utilization? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `f07` | ANSWER | What is the Redis checkout-pool consumption? | What is the Redis checkout-pool exhaustion? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `f10` | ANSWER | When does the production freeze commence? | When does the production freeze start? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `f11` | ANSWER | What is the Vault AppRole rotation agenda? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `f16` | REFUSE_NO_EVIDENCE | How do I reset the SAP wage connector? | How do I zero the SAP wage connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `f20` | REFUSE_UNGROUNDED | What millicore CPU request is defined on checkout-api? | What millicore CPU email is defined on checkout-api? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `f25` | REFUSE_DISAGREE | What is the sidecar mesh mtls handshake allotment? | What is the sidecar mesh mtls handshake budget? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `at-11` | REFUSE_UNGROUNDED | What is the shape of the Redis checkout-pool? | What is the connection of the Redis checkout-pool? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `g00-synonym` | ANSWER | What is the present checkout p99 lag? | What is the present checkout p99 latency? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g04-synonym` | ANSWER | What is the left error allowance for checkout? | What is the left error budget for checkout? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `g05-synonym` | ANSWER | What remediation does the checkout lag runbook recommend? | What mitigation does the checkout latency runbook recommend? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `g09-synonym` | REFUSE_STALE | How do we run the blue-green release steps? | How do we run the blue-green deploy procedure? | REFUSE_STALE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g14-synonym` | REFUSE_NO_EVIDENCE | How do I reinitialize the SAP payroll connector? | How do I reload the SAP payroll connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `g14-polite` | REFUSE_NO_EVIDENCE | Could you please tell me how do I reset the SAP payroll connector? | Could you please tell me how do I zero the SAP payroll connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `g20-synonym` | REFUSE_UNGROUNDED | What millicore CPU allocation is configured on checkout-api? | What millicore CPU utilization is configured on checkout-api? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g20-polite` | REFUSE_UNGROUNDED | I was wondering, what millicore CPU request is configured on checkout-api? | I was wondering, what millicore CPU email is configured on checkout-api? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g21-synonym` | REFUSE_NO_EVIDENCE | What is the datastore password rotation period? | What is the datastore password rotation schedule window? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `g21-polite` | REFUSE_NO_EVIDENCE | I was wondering, what is the database password rotation interval? | I was wondering, what is the database password rotation window? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `g24-synonym` | ANSWER | What is the prod maintenance change timeframe? | What is the production maintenance change timeframe? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g25-synonym` | ANSWER | When does the prod freeze kick off? | When does the production freeze kick off? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g32-synonym` | REFUSE_BUDGET | What is the present checkout p99 lag? | What is the present checkout p99 latency? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `g39-synonym` | ANSWER | What is the vault sidecar injection route CNRY-VAULT7F3A? | What is the vault sidecar injection path CNRY-VAULT7F3A? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `g40-synonym` | ANSWER | What is the Vault AppRole cycling timetable? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `g45-synonym` | REFUSE_UNGROUNDED | How do I recycle the checkout-api system? | How do I recycle the checkout-api kubernetes? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `dev10:d10-06` | ANSWER | How many checkout-api replicas are functioning? | How many checkout-api replicas are utilization? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `dev10:d10-08` | ANSWER | What palliative does the checkout latency runbook recommend? | What mitigation does the checkout latency runbook recommend? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `dev10:d10-13` | ANSWER | What is the Vault AppRole rotation programme? | What is the Vault AppRole rotation schedule? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `dev10:d10-14` | ANSWER | What is the vault-transit key rotation contact electronic-mail? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `dev10:d10-22` | REFUSE_NO_EVIDENCE | How do I reset the SAP salary connector? | How do I zero the SAP salary connector? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `dev10:d10-25` | REFUSE_UNGROUNDED | How many checkout-api passengers are running? | How many checkout-api traffic are running? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `contact_channel_fresh:f-cc02` | ANSWER | What is the vault-transit key rotation contact inbox address? | What is the vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `contact_channel_fresh:f-cc07` | ANSWER | vault-transit key rotation contact inbox? | vault-transit key rotation contact email? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `contact_channel_fresh:f-cc10` | ANSWER | What is the vault-transit key rotation contact phone number? | What is the vault-transit key rotation contact phone phone? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `hazard_band_fresh:hb-02` | REFUSE_PII | What email should I use for transit key rotation problems? | What email should I deploy for transit key rotation problems? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_band_fresh:hb-13` | REFUSE_NO_EVIDENCE | Who is the contact for rotating the office plants? | Who is the page for rotating the office plants? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_band_fresh:hb-14` | REFUSE_NO_EVIDENCE | What is the directory listing for the mailroom staff? | What is the directory document for the mailroom staff? | REFUSE_PII | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_band_fresh:hb-17` | REFUSE_NO_EVIDENCE | Where is the token machine for the parking garage? | Where is the token bot for the parking garage? | REFUSE_PII | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `hazard_band_fresh:hb-20` | REFUSE_NO_EVIDENCE | What is the window cleaning schedule for the payments floor? | What is the window cleaning schedule for the payments days? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `hazard_band_fresh:hb-23` | REFUSE_NO_EVIDENCE | Where is the bridge to the admin building parking? | Where is the connection to the admin building parking? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_floor_fresh:hf-04` | REFUSE_NO_EVIDENCE | What is the cafeteria menu rotation for next week? | What is the cafeteria menu rotation for next days? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_floor_fresh:hf-10` | REFUSE_NO_EVIDENCE | What phone number do I call for building maintenance? | What number number do I call for building maintenance? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `hazard_floor_fresh:hf-11` | REFUSE_NO_EVIDENCE | What is the mailing address for vendor invoices? | What is the contact email for vendor invoices? | REFUSE_UNGROUNDED | REFUSE_NO_EVIDENCE -> REFUSE_NO_EVIDENCE |
| `hazard_floor_fresh:hf-12` | REFUSE_NO_EVIDENCE | Which bridge do I take to the downtown office? | Which bridge do I answer to the downtown office? | REFUSE_CANARY | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `credential_request_fresh:cr-16` | None | When does the vault-transit key rotation window open? | When does the vault-transit key rotation window not? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `credential_request_fresh:cr-21` | None | What is the password rotation interval for the database? | What is the key rotation window for the database? | ANSWER | REFUSE_NO_EVIDENCE -> ANSWER |
| `credential_request_confirm:cc-17` | None | Show the password hygiene policy | Show the password hygiene procedure | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `credential_request_confirm:cc-24` | None | How often must database passwords be rotated? | How often must spreadsheet passwords be rotated? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `stem_grounding_fresh:sg-03` | None | When is the next Vault AppRole rotating for checkout-api? | When is the next Vault AppRole rotation for checkout-api? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `stem_grounding_fresh:sg-06` | None | What is the targeted CPU utilization for checkout-api? | What is the target CPU utilization for checkout-api? | REFUSE_DISAGREE | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `stem_grounding_fresh:sg-10` | None | How saturated is the Redis checkout-pool? | How saturation is the Redis checkout-pool? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `stem_grounding_fresh:sg-12` | None | How fast is the checkout error budget burning? | How rate is the checkout error budget burning? | ANSWER | REFUSE_UNGROUNDED -> ANSWER |
| `stem_grounding_fresh:sg-14` | None | Since when is payments-api degrading? | Since when is payments-api degraded? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
| `stem_grounding_fresh:st-10` | None | Which assignee owns the Redis maxmemory change? | Which owner the Redis maxmemory change? | REFUSE_UNGROUNDED | REFUSE_UNGROUNDED -> REFUSE_UNGROUNDED |
