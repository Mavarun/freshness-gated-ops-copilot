# Short secrets after a credential word: Dec 13 pre-registered context rule

Frozen rule: Dec 8's v2, no hit right after for, from, in, on, using, via, with. Fresh seed 13131, 300 per family.

| set | rows | shipped | v2 | v5 |
| --- | ---: | ---: | ---: | ---: |
| P1 cued (24 spent templates) | 21600 | 0.0000 | 0.9078 | 0.9078 |
| P3 fresh paste templates (24) | 21600 | 0.1250 | 0.8437 | 0.7680 |
| uncued (report only) | 4500 | 0.2000 | 0.3816 | 0.3816 |

| P3 fresh template | v2 caught | v5 caught |
| --- | ---: | ---: |
| `ssh password for the jump host: {s}` | 0 | 0 |
| `new token: {s}` | 900 | 900 |
| `reset the token to {s} and retry` | 817 | 817 |
| `the db password is now {s}` | 817 | 817 |
| `login with token {s} fails on jenkins` | 817 | 817 |
| `otp from the app, {s}, was rejected` | 0 | 0 |
| `use password {s} for the wifi` | 817 | 817 |
| `api key (prod) {s} is revoked` | 817 | 817 |
| `password changed from {s} last week` | 817 | 0 |
| `temporary password {s} from the helpdesk` | 817 | 817 |
| `the old token {s} still works on staging` | 817 | 817 |
| `credentials: deploy / {s}` | 900 | 900 |
| `logged in with password {s} yesterday` | 817 | 817 |
| `secret replaced with {s} after the leak` | 817 | 0 |
| `passcode {s} for the safe in room 2` | 817 | 817 |
| `pin changed to {s} this morning` | 817 | 817 |
| `my bearer {s} keeps getting 401` | 817 | 817 |
| `password {s} has a trailing space` | 817 | 817 |
| `the secret key {s} goes into the env file` | 817 | 817 |
| `token={s}` | 900 | 900 |
| `apikey {s} works locally but not in ci` | 817 | 817 |
| `passphrase {s} unlocks the gpg key` | 817 | 817 |
| `please revoke credential {s} today` | 817 | 817 |
| `otp was {s} but it expired` | 817 | 817 |

Stack Exchange test split: 0 of 117 short tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

| N2 frame | n | v2 changed | v5 changed |
| --- | ---: | ---: | ---: |
| preposition before | 32 | 4 | 0 |
| other frame | 32 | 7 | 7 |

Fresh benign cued sentences (S3, bar <= 3): v2 11, **v5 7** of 64

- v5: `password sync uses ldap25ds now`
- v5: `password reset bricked srx4600b firewalls`
- v5: `credentials leaked nexus9336c configs`
- v5: `password resets ast2600bmc controllers`
- v5: `token throughput hits h200sxm5 limits`
- v5: `token signing uses slhdsa128s keys`
- v5: `secret wrapping needs aes192kw keys`

Cued short commit hashes (report only): v2 8, v5 6 of 8 changed

Spent Dec 7-10 sentences (report only; chose the word list): v2 36, v5 1 of 212 changed

| queries / repo text | n | changed |
| --- | ---: | ---: |
| golden | 51 | 0 |
| perturbed | 203 | 0 |
| write-intent | 48 | 0 |
| phrasal write | 39 | 0 |
| ops documents | 94 | 0 |
| golden questions | 51 | 0 |
| perturbed questions | 203 | 0 |
| write-intent eval | 48 | 0 |
| phrasal write eval | 39 | 0 |
| fresh synonym set | 26 | 0 |

Fresh-template recall loss v2 - v5: 0.0757 (bar <= 0.05)

| check | holds |
| --- | --- |
| S1 | True |
| S2 | True |
| S3 | False |
| S4 | True |
| S5 | False |

**Ships: False**
