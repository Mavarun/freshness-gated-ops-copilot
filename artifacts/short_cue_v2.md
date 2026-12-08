# Short secrets after a credential word: Dec 8 pre-registered tightened rule

Frozen rule: Dec 7 cue, >= 3 letter / digit runs, >= 5.5 bits/char. Fresh seed 8080, 100 per family.

| set | rows | caught (shipped) | caught (v2 on) |
| --- | ---: | ---: | ---: |
| P1 cued (24 templates) | 7200 | 0.0000 | 0.9333 |
| uncued (report only) | 1500 | 0.2000 | 0.3867 |

| P1 family | n | shipped | v2 on |
| --- | ---: | ---: | ---: |
| short_lower_alnum | 2400 | 0 | 2256 |
| short_hex | 2400 | 0 | 2304 |
| short_base62 | 2400 | 0 | 2160 |

P1 distinct secrets missed: 20 of 300; e.g. `1l6rqsadisk`, `2bsbmjqhm`, `6kdugvbg`, `8kbrbkzaweg`, `9x96obpsjc`, `anni2sey`, `azahigjt3`, `b63573822`, `bm32iqui03`, `bysiy9ut`

| P1 template | shipped | v2 on |
| --- | ---: | ---: |
| `my vault token {s} returns 403` | 0 | 280 |
| `password {s} stopped working on the bastion` | 0 | 280 |
| `tried api key {s} against payments-api and got 401` | 0 | 280 |
| `bearer {s} rejected by checkout-api` | 0 | 280 |
| `otp {s} fails on grafana` | 0 | 280 |
| `the passcode {s} does not unlock the console` | 0 | 280 |
| `secret {s} leaked in the deploy log, rotate it` | 0 | 280 |
| `pin {s} for the oncall phone no longer works` | 0 | 280 |
| `access key {s} denied on the s3 bucket` | 0 | 280 |
| `the token for ci, {s}, expired yesterday` | 0 | 280 |
| `can you check why the credentials admin {s} fail on postgres` | 0 | 280 |
| `here is the apikey {s} for the billing job` | 0 | 280 |
| `my password {s} no longer works on the vpn` | 0 | 280 |
| `rotate token {s} before friday` | 0 | 280 |
| `the api key {s} is hitting rate limits` | 0 | 280 |
| `bearer {s} was copied into the ticket` | 0 | 280 |
| `otp {s} expired before i typed it` | 0 | 280 |
| `pin {s} locks the badge reader` | 0 | 280 |
| `secret {s} was committed to the repo` | 0 | 280 |
| `passcode {s} unlocks the backup console` | 0 | 280 |
| `access key {s} belongs to the old service account` | 0 | 280 |
| `credentials svc_backup {s} stopped working` | 0 | 280 |
| `pwd {s} for the staging database` | 0 | 280 |
| `apikey {s} returns unauthorized` | 0 | 280 |

Stack Exchange test split: 0 of 117 letter+digit 8-11 character tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

Fresh benign cued sentences (V3): 6 of 64 changed (bar <= 3)

- `credentials on asa5525x firewalls rotate quarterly`
- `secret key via pbkdf2hmac derivation is slow`
- `token signing with secp384r1 keys`
- `secret key on secp521r1 curve`
- `token limits on llama370b are lower`
- `token counts from gpt4turbo are off`

Cued short commit hashes (report only): 8 of 8 changed

- `rolled back the token patch 9e4c7a1b`
- `password fix commit 3f9a2c1e`
- `secret scanner build 7b2e91d4 passed`
- `token regression from a41c0f9e`
- `credential helper sha 5d8e3b7a reverted`
- `otp bugfix 0c6f2e9d deployed`
- `apikey change in e7b19a4c`
- `bearer parsing fix 2a9d4e7f`

Dec 7's 20 spent sentences (report only): 0 of 20 changed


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
| V1 | True |
| V2 | True |
| V3 | False |
| V4 | True |

**Ships: False**
