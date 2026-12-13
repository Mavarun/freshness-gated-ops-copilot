# Dec 13 context rule: post-hoc reading (selects nothing; the sets are spent)

Word right before each fresh benign flag v5 kept: `password sync uses ldap25ds now` (uses), `password reset bricked srx4600b firewalls` (bricked), `credentials leaked nexus9336c configs` (leaked), `password resets ast2600bmc controllers` (resets), `token throughput hits h200sxm5 limits` (hits), `token signing uses slhdsa128s keys` (uses), `secret wrapping needs aes192kw keys` (needs)

Fresh paste templates v5 lost: `password changed from {s} last week`, `secret replaced with {s} after the leak`

Reading, not a pick: a hit only when the cue word is right before the token (`adjacent`).

| set | n | v2 | v5 | adjacent |
| --- | ---: | ---: | ---: | ---: |
| p1 recall | 21600 | 0.9078 | 0.9078 | 0.7943 |
| p3 recall | 21600 | 0.8437 | 0.7680 | 0.5789 |
| n2 changed | 64 | 11 | 7 | 0 |
| n2_prep changed | 32 | 4 | 0 | 0 |
| n2_other changed | 32 | 7 | 7 | 0 |
| hashes changed | 8 | 8 | 6 | 0 |

Templates `adjacent` loses on P1: `the token for ci, {s}, expired yesterday`, `can you check why the credentials admin {s} fail on postgres`, `credentials svc_backup {s} stopped working`

Templates `adjacent` loses on P3: `reset the token to {s} and retry`, `the db password is now {s}`, `api key (prod) {s} is revoked`, `password changed from {s} last week`, `secret replaced with {s} after the leak`, `pin changed to {s} this morning`, `otp was {s} but it expired`
