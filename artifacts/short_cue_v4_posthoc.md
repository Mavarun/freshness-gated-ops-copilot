# Dec 10 version-shape rule: post-hoc reading (selects nothing)

Why v2's fresh benign flags escaped the frozen shape: suffix >= 3 letters 6, 1-letter stem 4, stem score >= 4.5 4, 2+ trailing digits 2.

| token | kind | reason | stem bits |
| --- | --- | --- | ---: |
| `ruby33dev` | os / runtime / server / app / device | suffix >= 3 letters | 4.22 |
| `jira9lts` | os / runtime / server / app / device | suffix >= 3 letters | 5.24 |
| `rke2v128` | os / runtime / server / app / device | 2+ trailing digits | 4.21 |
| `c9300l48` | network / hardware | 1-letter stem | 4.52 |
| `n9k93180yc` | network / hardware | 1-letter stem | 4.77 |
| `dl360g11` | network / hardware | 2+ trailing digits | 4.89 |
| `ucsc220m6` | network / hardware | stem score >= 4.5 | 5.63 |
| `epyc9654p` | network / hardware | stem score >= 4.5 | 5.74 |
| `ryzen7950x` | network / hardware | stem score >= 4.5 | 4.88 |
| `qfx5120x` | network / hardware | stem score >= 4.5 | 5.98 |
| `blake3xof` | algorithm / curve / scheme | suffix >= 3 letters | 3.74 |
| `x25519kem` | algorithm / curve / scheme | 1-letter stem | 5.85 |
| `rsa4096pss` | algorithm / curve / scheme | suffix >= 3 letters | 4.61 |
| `p384sha384` | algorithm / curve / scheme | 1-letter stem | 4.4 |
| `aes256siv` | algorithm / curve / scheme | suffix >= 3 letters | 3.71 |
| `phi35moe` | ML model | suffix >= 3 letters | 4.15 |

Design grid re-read on the fresh sets (288 cells, 16 fresh v2 flags, v2 recall 0.9089): **0 cells pass both S1 and S3**.

- fewest flags left with recall >= 0.90: stem >= 3, suffix <= 3, trailing <= 1, stem score < 4.7: 11 fresh flags left, fresh recall 0.9011
- fewest flags left at any recall: stem >= 1, suffix <= 3, trailing <= 2, stem score none: 3 fresh flags left, fresh recall 0.7844
