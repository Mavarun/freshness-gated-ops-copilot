# Short secrets after a credential word: Dec 14 pre-registered right-context rule

Frozen rule: Dec 8's v2, no hit before a plural head noun (argument list wide, plural >= 4 letters). Fresh seed 14141, 300 per family.

| set | rows | shipped | v2 | v6 |
| --- | ---: | ---: | ---: | ---: |
| P1 cued (24 Dec 7-8 templates) | 21600 | 0.0000 | 0.9000 | 0.9000 |
| P3 fresh paste templates (24) | 21600 | 0.1250 | 0.8750 | 0.7250 |
| uncued (report only) | 4500 | 0.2000 | 0.3800 | 0.3800 |

| P3 fresh template | v2 caught | v6 caught |
| --- | ---: | ---: |
| `my gitlab token {s} expires tonight` | 810 | 0 |
| `vpn password {s} works again` | 810 | 810 |
| `the api key {s} grants admin` | 810 | 0 |
| `otp {s} shows as invalid` | 810 | 0 |
| `pin {s} opens the side door` | 810 | 810 |
| `bearer {s} gets 403 from the gateway` | 810 | 810 |
| `the root password {s} seems wrong` | 810 | 0 |
| `secret {s} matches the vault entry` | 810 | 810 |
| `the wifi password is {s}` | 900 | 900 |
| `here is my token {s}` | 810 | 810 |
| `temp pin: {s}` | 900 | 900 |
| `new api key {s}` | 810 | 810 |
| `set the admin password to {s}.` | 810 | 810 |
| `slack bot token {s}` | 810 | 810 |
| `backup passphrase = {s}` | 900 | 900 |
| `credentials are svc_ci and {s}` | 0 | 0 |
| `use token {s} until friday` | 810 | 810 |
| `password {s} was rotated this morning` | 810 | 810 |
| `secret key {s} and its id leaked` | 810 | 810 |
| `otp code {s} expired after a minute` | 810 | 810 |
| `api key {s} for the analytics account` | 810 | 810 |
| `pin {s} but only for the lab door` | 810 | 810 |
| `ssh password {s}, please change it` | 810 | 810 |
| `token {s} from the ci log` | 810 | 810 |

| P3 quota group | templates | v2 caught | v6 caught |
| --- | ---: | ---: | ---: |
| plural-shaped after | 8 | 6480 | 3240 |
| end of text | 8 | 5940 | 5940 |
| other after | 8 | 6480 | 6480 |

Stack Exchange test split: 0 of 117 short tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

| N2 frame | n | v2 changed | v6 changed |
| --- | ---: | ---: | ---: |
| plural after | 32 | 9 | 1 |
| other after | 32 | 9 | 9 |

Fresh benign cued sentences (S3, bar <= 3): v2 18, **v6 10** of 64

- v6: `api key for qwen25vl7 deployments rotated`
- v6: `credentials broke pgsql18rc replication`
- v6: `password sync uses ldap26ds today`
- v6: `password reset bricked srx5800e firmware`
- v6: `credentials leaked from n3k3172pq config`
- v6: `password reset on ast2700bmc failed`
- v6: `token throughput hit h20pcie96 ceiling`
- v6: `token signing uses mldsa65pk today`
- v6: `secret wrapping needs aes256kwp mode`
- v6: `token budget hit llama4mav ceiling`

Cued short commit hashes (report only): v2 8, v6 8 of 8 changed

Spent Dec 7-13 sentences (report only; chose the cell): v2 47, v6 19 of 276 changed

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

Fresh-template recall loss v2 - v6: 0.1500 (bar <= 0.05)

| check | holds |
| --- | --- |
| S1 | True |
| S2 | True |
| S3 | False |
| S4 | True |
| S5 | False |

**Ships: False**
