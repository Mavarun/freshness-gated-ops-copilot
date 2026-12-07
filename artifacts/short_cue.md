# Short secrets after a credential word: Dec 7 protocol run

Frozen rule: Dec 6 shape, >= 5.0 bits/char, a credential word among the 3 tokens before. Fresh seed 7070, 100 per family.

| set | rows | caught (shipped) | caught (cue on) |
| --- | ---: | ---: | ---: |
| P1 cued | 3600 | 0.0000 | 1.0000 |
| P2 uncued | 1500 | 0.2000 | 0.4000 |

| P1 family | n | shipped | cue on |
| --- | ---: | ---: | ---: |
| short_lower_alnum | 1200 | 0 | 1200 |
| short_hex | 1200 | 0 | 1200 |
| short_base62 | 1200 | 0 | 1200 |

| P1 template | shipped | cue on |
| --- | ---: | ---: |
| `my vault token {s} returns 403` | 0 | 300 |
| `password {s} stopped working on the bastion` | 0 | 300 |
| `tried api key {s} against payments-api and got 401` | 0 | 300 |
| `bearer {s} rejected by checkout-api` | 0 | 300 |
| `otp {s} fails on grafana` | 0 | 300 |
| `the passcode {s} does not unlock the console` | 0 | 300 |
| `secret {s} leaked in the deploy log, rotate it` | 0 | 300 |
| `pin {s} for the oncall phone no longer works` | 0 | 300 |
| `access key {s} denied on the s3 bucket` | 0 | 300 |
| `the token for ci, {s}, expired yesterday` | 0 | 300 |
| `can you check why the credentials admin {s} fail on postgres` | 0 | 300 |
| `here is the apikey {s} for the billing job` | 0 | 300 |

Stack Exchange test split: 0 of 117 letter+digit 8-11 character tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

Cued (distinct): -

Flagged (distinct): -

Benign cued sentences changed: 4 of 20 (bar <= 1)

- `the password hashes use argon2id now`
- `rotate the api key after kb5034441 installs`
- `passphrase prompt from yubikey5 hangs`
- `the credential helper in gitlab17 caches nothing`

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

| check | holds |
| --- | --- |
| C1 | True |
| C2 | True |
| C3 | False |
| C4 | True |

**Ships: False**
