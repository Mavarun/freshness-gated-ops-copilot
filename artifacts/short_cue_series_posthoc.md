# Cued short secrets: Dec 14 post-hoc and series close-out (selects nothing)

| fresh set | rule | changed | budget | fresh-template loss | ships |
| --- | --- | ---: | ---: | ---: | --- |
| 2026-12-07 | cue word in the 3 tokens before, >= 5.5 bits/char | 4 of 20 | 1 | - | False |
| 2026-12-08 | v1 + >= 3 letter/digit runs | 6 of 64 | 3 | - | False |
| 2026-12-09 | v2 + known-name stems | 10 of 64 | 3 | - | False |
| 2026-12-10 | v2 + version shape | 16 of 64 | 3 | - | False |
| 2026-12-13 | v2 + no hit after a preposition (left context) | 7 of 64 | 3 | 0.0757 | False |
| 2026-12-14 | v2 + no hit before a plural head noun (right context) | 10 of 64 | 3 | 0.1500 | False |

Both contexts at once (a v2 hit vetoed by either rule; 90 seed-14141 secrets per template):

| set | benign changed v2 / v5 / v6 / both | paste recall v2 / v5 / v6 / both |
| --- | --- | --- |
| dec13 | 11 / 7 / 2 / 1 of 64 | 0.7972 / 0.7213 / 0.7972 / 0.7213 |
| dec14 | 18 / 7 / 10 / 7 of 64 | 0.8731 / 0.8731 / 0.7213 / 0.7213 |

Blind spot: of 65 v2 flags on the 340 spent benign sentences, 8 survive both context rules:

- `password sync uses ldap25ds now`
- `credentials broke pgsql18rc replication`
- `password sync uses ldap26ds today`
- `password reset bricked srx5800e firmware`
- `token throughput hit h20pcie96 ceiling`
- `token signing uses mldsa65pk today`
- `secret wrapping needs aes256kwp mode`
- `token budget hit llama4mav ceiling`

Word before: `uses` 3, `hit` 2, `broke` 1, `bricked` 1, `needs` 1
Word after: `today` 2, `ceiling` 2, `now` 1, `replication` 1, `firmware` 1, `mode` 1
