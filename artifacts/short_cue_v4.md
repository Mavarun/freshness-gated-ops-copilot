# Short secrets after a credential word: Dec 10 pre-registered version-shape rule

Frozen rule: Dec 8's v2 plus the version-shape exclusion (no vocabulary). Fresh seed 10101, 300 per family.

| set | rows | shipped | v2 | v3 | v4 | v4_stems |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P1 cued (24 templates) | 21600 | 0.0000 | 0.9089 | 0.9089 | 0.9067 | 0.9067 |
| uncued (report only) | 4500 | 0.2000 | 0.3818 | 0.3818 | 0.3813 | 0.3813 |

| P1 family | n | shipped | v2 | v3 | v4 | v4_stems |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| short_lower_alnum | 7200 | 0 | 6480 | 6480 | 6456 | 6456 |
| short_hex | 7200 | 0 | 6720 | 6720 | 6696 | 6696 |
| short_base62 | 7200 | 0 | 6432 | 6432 | 6432 | 6432 |

P1 distinct secrets missed by v4: 84 of 900; e.g. `037419bd`, `0olzyajza`, `10729195c`, `1dcglqjfix`, `1dokwcfop`, `1fubnlgs`, `1hztfiqcb`, `1nfrvytmsh`, `1yxkjmetcv`, `26uxroowrry`

Stack Exchange test split: 0 of 117 letter+digit 8-11 character tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

Fresh benign cued sentences (S3, bar <= 3 for v4): v2 16, v3 12, **v4 16**, v4 + stems 12 of 64 changed

- v4: `secret handling in ruby33dev images is broken`
- v4: `token for jira9lts automation expired`
- v4: `token on rke2v128 nodes rotated`
- v4: `password recovery on c9300l48 switches`
- v4: `credentials on n9k93180yc leaf switches expired`
- v4: `password for dl360g11 ilo is unset`
- v4: `credentials for ucsc220m6 cimc are shared`
- v4: `secret scanning on epyc9654p hosts`
- v4: `token throughput on ryzen7950x builders`
- v4: `password recovery on qfx5120x spines`
- v4: `secret key for blake3xof must be 32 bytes`
- v4: `token exchange using x25519kem keys`
- v4: `token signing with rsa4096pss keys`
- v4: `token signing on p384sha384 profiles`
- v4: `secret wrapping with aes256siv is default`
- v4: `api key for phi35moe endpoint rotated`

Cued short commit hashes (report only): v2 8, v3 8, **v4 8**, v4 + stems 8 of 8 changed

- v4: `rolled back the token patch 9e4c7a1b`
- v4: `password fix commit 3f9a2c1e`
- v4: `secret scanner build 7b2e91d4 passed`
- v4: `token regression from a41c0f9e`
- v4: `credential helper sha 5d8e3b7a reverted`
- v4: `otp bugfix 0c6f2e9d deployed`
- v4: `apikey change in e7b19a4c`
- v4: `bearer parsing fix 2a9d4e7f`

Dec 7's 20 spent sentences (report only): v2 0, v3 0, **v4 0**, v4 + stems 0 of 20 changed


Dec 8's 64 spent sentences (report only): v2 6, v3 0, **v4 2**, v4 + stems 0 of 64 changed

- v4: `secret key via pbkdf2hmac derivation is slow`
- v4: `token counts from gpt4turbo are off`

Dec 9's 64 spent sentences (report only): v2 14, v3 10, **v4 8**, v4 + stems 5 of 64 changed

- v4: `otp autofill on ios17beta3 builds fails`
- v4: `credentials for aruba6300m switches are shared`
- v4: `token throughput on rtx3090ti cards`
- v4: `api key for a100sxm4 nodes has a quota`
- v4: `secret scanning on xeon8380h hosts`
- v4: `secret wrapping with aes128gcm is default`
- v4: `password hashing with pbkdf2sha1 is legacy`
- v4: `token count on qwen2vl7b is high`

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
| S1 | True |
| S2 | True |
| S3 | False |
| S4 | True |

**Ships: False**
