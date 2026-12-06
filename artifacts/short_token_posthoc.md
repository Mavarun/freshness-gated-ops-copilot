# Short-token post-hoc (selects nothing)

## Why fresh secrets are missed

| family | caught | runs < 4 | score < 5.0 | excluded shape |
| --- | ---: | ---: | ---: | ---: |
| short_lower_alnum | 216 | 83 | 0 | 1 |
| short_hex | 240 | 60 | 0 | 0 |
| short_base62 | 128 | 172 | 0 | 0 |

## Outside flags by class (test split)

- duration: 2
- other (random-looking): 6
- hex-only (hash / id fragment): 1
- named standard / OS release: 4

Rule rate: train 0.0455 of 1012 tokens, test 0.1111 of 117.

## Sensitivity grid (reported only)

| min runs | threshold | fresh recall | SE train rate | SE test rate |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 4.5 | 0.9367 | 0.2994 | 0.359 |
| 3 | 5.0 | 0.9344 | 0.1403 | 0.2051 |
| 3 | 5.5 | 0.92 | 0.0899 | 0.1538 |
| 3 | 6.0 | 0.7956 | 0.0395 | 0.0769 |
| 4 | 4.5 | 0.6489 | 0.0484 | 0.1197 |
| 4 | 5.0 | 0.6489 | 0.0455 | 0.1111 |
| 4 | 5.5 | 0.6444 | 0.0366 | 0.1111 |
| 4 | 6.0 | 0.58 | 0.0198 | 0.0684 |
| 5 | 4.5 | 0.4889 | 0.0257 | 0.0598 |
| 5 | 5.0 | 0.4889 | 0.0237 | 0.0598 |
| 5 | 5.5 | 0.4844 | 0.0198 | 0.0598 |
| 5 | 6.0 | 0.4444 | 0.0158 | 0.0513 |
| 6 | 4.5 | 0.2467 | 0.0089 | 0.0171 |
| 6 | 5.0 | 0.2467 | 0.0089 | 0.0171 |
| 6 | 5.5 | 0.2467 | 0.0089 | 0.0171 |
| 6 | 6.0 | 0.2311 | 0.0079 | 0.0085 |
