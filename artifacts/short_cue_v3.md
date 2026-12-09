# Short secrets after a credential word: Dec 9 pre-registered name-stem rule

Frozen rule: Dec 8's v2 plus the known-name-stem exclusion. Fresh seed 9090, 100 per family.

| set | rows | shipped | v2 | v3 | v3_train_only |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 cued (24 templates) | 7200 | 0.0000 | 0.9133 | 0.9133 | 0.9133 |
| uncued (report only) | 1500 | 0.2000 | 0.3827 | 0.3827 | 0.3827 |

| P1 family | n | shipped | v2 | v3 | v3_train_only |
| --- | ---: | ---: | ---: | ---: | ---: |
| short_lower_alnum | 2400 | 0 | 2232 | 2232 | 2232 |
| short_hex | 2400 | 0 | 2280 | 2280 | 2280 |
| short_base62 | 2400 | 0 | 2064 | 2064 | 2064 |

P1 distinct secrets missed by v3: 26 of 300; e.g. `023293864b`, `1382330335f`, `27lwcxvc`, `4ehdyjcpu`, `5921xilp`, `666sdtvk`, `6mlyhuuemsk`, `6vopxgzcpxw`, `863105390ee`, `8cueozbz`

Stack Exchange test split: 0 of 117 letter+digit 8-11 character tokens flagged (**0.0000**, bar <= 0.05); 0 carry a cue.

Fresh benign cued sentences (S3, bar <= 3 for v3): v2 14, **v3 10**, train-stems-only 14 of 64 changed

- v3: `password sync on suse15sp5 hosts is delayed`
- v3: `otp autofill on ios17beta3 builds fails`
- v3: `credentials on isr4331k9 routers expired`
- v3: `token login to idrac9fw consoles fails`
- v3: `credentials for aruba6300m switches are shared`
- v3: `token throughput on rtx3090ti cards`
- v3: `api key for a100sxm4 nodes has a quota`
- v3: `secret scanning on xeon8380h hosts`
- v3: `token signing with ed25519sk keys`
- v3: `api key for gemma29b serving`

Cued short commit hashes (report only): v2 8, **v3 8**, train-stems-only 8 of 8 changed

- v3: `rolled back the token patch 9e4c7a1b`
- v3: `password fix commit 3f9a2c1e`
- v3: `secret scanner build 7b2e91d4 passed`
- v3: `token regression from a41c0f9e`
- v3: `credential helper sha 5d8e3b7a reverted`
- v3: `otp bugfix 0c6f2e9d deployed`
- v3: `apikey change in e7b19a4c`
- v3: `bearer parsing fix 2a9d4e7f`

Dec 7's 20 spent sentences (report only): v2 0, **v3 0**, train-stems-only 0 of 20 changed


Dec 8's 64 spent sentences (report only): v2 6, **v3 0**, train-stems-only 4 of 64 changed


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
