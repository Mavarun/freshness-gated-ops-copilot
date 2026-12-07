# Cued short tokens: post-hoc reading (selects nothing)

| benign sentence | token | bits/char | runs | score >= 5.0 | Dec 6 run floor drops |
| --- | --- | ---: | ---: | --- | --- |
| the password hashes use argon2id now | `argon2id` | 5.02 | 3 | True | True |
| password manager 1password crashes on login | `1password` | 4.303 | 2 | False | True |
| token signing moved to aes256gcm last sprint | `aes256gcm` | 5.349 | 3 | True | True |
| rotate the api key after kb5034441 installs | `kb5034441` | 6.265 | 2 | True | True |
| the secret store runs on postgres16 | `postgres16` | 3.848 | 2 | False | True |
| otp codes drift on android13 phones | `android13` | 3.74 | 2 | False | True |
| pin the runtime to nodejs20 in ci | `nodejs20` | 4.074 | 2 | False | True |
| passphrase prompt from yubikey5 hangs | `yubikey5` | 5.125 | 2 | True | True |
| credentials are encrypted with chacha20 at rest | `chacha20` | 4.042 | 2 | False | True |
| password policy on win11pro blocks reuse | `win11pro` | 4.711 | 3 | False | True |
| token expiry broke after the ubuntu2204 upgrade | `ubuntu2204` | 4.044 | 2 | False | True |
| secret scanning flags base64url strings | `base64url` | 4.687 | 3 | False | True |
| access key rotation for awscliv2 users | `awscliv2` | 4.752 | 2 | False | True |
| the token bucket in haproxy2 limits bursts | `haproxy2` | 4.453 | 2 | False | True |
| bearer auth via keycloak26 drops headers | `keycloak26` | 4.626 | 2 | False | True |
| password reset mails from postfix3 queue up | `postfix3` | 4.168 | 2 | False | True |
| pin sha256sum output in the release notes | `sha256sum` | 4.976 | 3 | False | True |
| the credential helper in gitlab17 caches nothing | `gitlab17` | 5.003 | 2 | True | True |
| api key usage on python311 workers spiked | `python311` | 4.268 | 2 | False | True |
| secret key length for hmacsha256 is 32 bytes | `hmacsha256` | 5.089 | 2 | True | True |

| min runs | threshold | cued recall | benign identifiers over the floors (cue ignored) |
| ---: | ---: | ---: | ---: |
| 0 | 5.0 | 1.0000 | 6 |
| 0 | 5.5 | 0.9833 | 1 |
| 0 | 6.0 | 0.8167 | 1 |
| 0 | 6.5 | 0.3967 | 0 |
| 2 | 5.0 | 1.0000 | 6 |
| 2 | 5.5 | 0.9833 | 1 |
| 2 | 6.0 | 0.8167 | 1 |
| 2 | 6.5 | 0.3967 | 0 |
| 3 | 5.0 | 0.9400 | 2 |
| 3 | 5.5 | 0.9333 | 0 |
| 3 | 6.0 | 0.7833 | 0 |
| 3 | 6.5 | 0.3800 | 0 |
| 4 | 5.0 | 0.6900 | 0 |
| 4 | 5.5 | 0.6867 | 0 |
| 4 | 6.0 | 0.6000 | 0 |
| 4 | 6.5 | 0.3067 | 0 |

| SE split | short tokens | with a cue | flagged | cued tokens |
| --- | ---: | ---: | ---: | --- |
| train | 1012 | 10 | 1 | 1bldabla, 1password, esscertidv2, fail2ban, keepass2, password2, w4nezperce |
| test | 117 | 0 | 0 | - |
