# Ops-usage vectors: design grid on dev synonym pairs only

63 novel dev words of the dev pairs (no held-out pair is read). Hit = the top-1 corpus word is a content word of the key the replacement stood in for.

| window | rank | covered | top-1 hits | key in top 3 | median cos, hits | median cos, misses |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 1 | `cos` | 51 | 6 | 15 | 0.492 | 0.469 |
| 1 | `cos_cooc` | 51 | 8 | 15 | 0.492 | 0.388 |
| 2 | `cos` | 56 | 3 | 14 | 0.541 | 0.466 |
| 2 | `cos_cooc` | 56 | 4 | 10 | 0.508 | 0.397 |
| 5 | `cos` | 54 | 4 | 14 | 0.514 | 0.511 |
| 5 | `cos_cooc` | 54 | 5 | 11 | 0.494 | 0.390 |

Chosen cell: window 1, `cos_cooc`. Floor rule -> 0.65.

| floor | top-1 hits >= floor | top-1 misses >= floor |
| ---: | ---: | ---: |
| 0.30 | 8 | 43 |
| 0.35 | 7 | 37 |
| 0.40 | 6 | 21 |
| 0.45 | 6 | 14 |
| 0.50 | 4 | 10 |
| 0.55 | 3 | 9 |
| 0.60 | 1 | 2 |
| 0.65 | 1 | 1 |
| 0.70 | 1 | 0 |
| 0.75 | 1 | 0 |
| 0.80 | 1 | 0 |
| 0.85 | 0 | 0 |

Top-1 hits of the chosen cell: `usage` -> `utilization` (0.823), `undo` -> `rollback` (0.553), `location` -> `path` (0.563), `begin` -> `start` (0.509), `clear` -> `flush` (0.351), `runbook` -> `playbook` (0.329), `snapshot` -> `checkpoint` (0.475), `throughput` -> `qps` (0.456).
