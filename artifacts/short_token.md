# Short format-free secrets (8-11 characters): Dec 6 protocol run

Frozen rule: letters+digits, no 0x literal / resolution, >= 4 letter/digit runs, >= 5.0 bits/char. Fresh seed 6060, 300 per family.

| family | gated | caught | n |
| --- | --- | ---: | ---: |
| short_lower_alnum | yes | 216 | 300 |
| short_hex | yes | 240 | 300 |
| short_base62 | yes | 128 | 300 |
| short_symbols | report only | 33 | 300 |

Pooled recall (gated families): **0.649** (bar >= 0.6).

| repo text | 8-11 char tokens | letter+digit | flagged |
| --- | ---: | ---: | --- |
| ops documents | 255 | 0 | - |
| golden questions | 57 | 0 | - |
| perturbed questions | 255 | 0 | - |
| write-intent eval | 22 | 0 | - |
| phrasal write eval | 18 | 0 | - |
| fresh synonym set | 37 | 0 | - |

Stack Exchange test split: 13 of 117 letter+digit 8-11 character tokens flagged (**0.1111**, bar <= 0.05).

Flagged (distinct): `0b2qjxg7`, `0h09min0s`, `0h10min10s`, `18atcskd2w`, `1b2qjxd7`, `4b2qjxd7`, `d5d05cdb`, `secp384r1`, `secp521r1`, `sles11sp4`

| queries | n | redaction changes |
| --- | ---: | ---: |
| golden | 51 | 0 |
| perturbed | 203 | 0 |
| write-intent | 48 | 0 |
| phrasal write | 39 | 0 |

| check | holds |
| --- | --- |
| S1 | True |
| S2 | True |
| S3 | False |
| S4 | True |

**Ships: False**
