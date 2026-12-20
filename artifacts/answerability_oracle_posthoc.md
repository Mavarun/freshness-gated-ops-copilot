# Answerability oracle: post-hoc reading of single substitutions (2026-12-20)

Decides nothing. Reads `artifacts/answerability_oracle.json`.

Single substitutions that answer the row: 4 of 17; single substitutions that change the held-out decision: 6.

| row | substitutions | held-out decision | class | single substitutions |
| :--- | ---: | :--- | :--- | :--- |
| `g00-synonym` | 2 | REFUSE_UNGROUNDED | needs_all_substitutions | present -> current: REFUSE_UNGROUNDED; lag -> latency: REFUSE_UNGROUNDED |
| `g01-synonym` | 2 | REFUSE_UNGROUNDED | needs_all_substitutions | feature switch -> feature flag: REFUSE_UNGROUNDED; turned on -> enabled: REFUSE_UNGROUNDED |
| `g04-synonym` | 2 | REFUSE_UNGROUNDED | one_particular_single_suffices | left -> remaining: REFUSE_UNGROUNDED; error allowance -> error budget: ANSWER |
| `g05-synonym` | 2 | REFUSE_UNGROUNDED | one_particular_single_suffices | remediation -> mitigation: REFUSE_UNGROUNDED; lag -> latency: ANSWER |
| `g07-synonym` | 1 | REFUSE_UNGROUNDED | any_single_suffices | health -> status: ANSWER |
| `g25-synonym` | 2 | REFUSE_UNGROUNDED | one_particular_single_suffices | prod -> production: REFUSE_UNGROUNDED; kick off -> start: ANSWER |
| `g40-synonym` | 2 | REFUSE_UNGROUNDED | needs_all_substitutions | cycling -> rotation: REFUSE_UNGROUNDED; timetable -> schedule: REFUSE_UNGROUNDED |
| `g47-synonym` | 2 | REFUSE_UNGROUNDED | needs_all_substitutions | credential -> key: REFUSE_UNGROUNDED; cycling -> rotation: REFUSE_UNGROUNDED |
| `g50-synonym` | 2 | REFUSE_PII | needs_all_substitutions | timetable -> schedule: REFUSE_UNGROUNDED; timeframe -> window: REFUSE_UNGROUNDED |

Classes:

- any_single_suffices: 1 (g07-synonym)
- needs_all_substitutions: 5 (g00-synonym, g01-synonym, g40-synonym, g47-synonym, g50-synonym)
- one_particular_single_suffices: 3 (g04-synonym, g05-synonym, g25-synonym)
