# Right-context signal: design reading on spent data (Dec 14)

Spent benign sentences: 276; Dec 8's v2 flags 47, of which 30 are followed by a plural-shaped word.

Word right after the flagged token: `keys` 7, `is` 4, `hosts` 3, `nodes` 3, `firewalls` 2, `are` 2, `switches` 2, `derivation` 1, `curve` 1, `builds` 1, `routers` 1, `consoles` 1, `cards` 1, `jobs` 1, `serving` 1, `images` 1, `automation` 1, `leaf` 1, `ilo` 1, `cimc` 1, `builders` 1, `spines` 1, `must` 1, `profiles` 1, `endpoint` 1, `phones` 1, `idrac` 1, `now` 1, `configs` 1, `controllers` 1, `limits` 1

Word right after the secret in the 48 spent paste templates (`$` = end of text): `returns`, `stopped`, `against`, `rejected`, `fails`, `does`, `leaked`, `for`, `denied`, `expired`, `fail`, `for`, `no`, `before`, `is`, `was`, `expired`, `locks`, `was`, `unlocks`, `belongs`, `stopped`, `for`, `returns`, `$`, `$`, `and`, `$`, `fails`, `was`, `for`, `is`, `last`, `from`, `still`, `$`, `yesterday`, `after`, `for`, `this`, `keeps`, `has`, `goes`, `$`, `works`, `unlocks`, `today`, `but`

| argument list | min plural length | spent flags removed | templates suppressed |
| --- | ---: | ---: | ---: |
| core | 4 | 30 of 47 | 3 |
| core | 6 | 15 of 47 | 1 |
| wide | 4 | 28 of 47 | 0 |
| wide | 6 | 14 of 47 | 0 |

**Selected:** argument list `wide`, plural >= 4 letters: removes 28 spent flags, suppresses 0 of the spent paste templates.

Left flagged: `pbkdf2hmac`, `secp521r1`, `llama370b`, `gpt4turbo`, `isr4331k9`, `aes128gcm`, `pbkdf2sha1`, `qwen2vl7b`, `gemma29b`, `jira9lts`, `rke2v128`, `n9k93180yc`, `dl360g11`, `ucsc220m6`, `blake3xof`, `aes256siv`, `phi35moe`, `r750xs16`, `ldap25ds`

Stack Exchange train (real text, report only): 1012 short tokens, 10 with a cue in the window, 0 of them before a plural head noun. Words after: `and` 2, `instead` 1, `what` 1, `on` 1, `for` 1, `$` 1, `can` 1, `note` 1, `as` 1
