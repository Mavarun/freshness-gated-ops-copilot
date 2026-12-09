# Dec 9 name-stem rule: post-hoc reading (selects nothing)

Fresh stems the vocabulary knows: 22 of 64; of v2's flags, 4 have a known stem; 2 have no stem of >= 3 letters at all (`a100sxm4`, `ed25519sk`).

Good-Turing missing mass of Stack Exchange train stems: 148 singleton stems / 715 stemmed tokens = **0.2070**

| kind | n | stem known | v2 flags | v3 flags |
| --- | ---: | ---: | ---: | ---: |
| os / runtime / server / app / device | 36 | 12 | 2 | 2 |
| network / hardware | 10 | 1 | 6 | 6 |
| algorithm / curve / hash | 8 | 5 | 3 | 1 |
| ticket / KB id | 5 | 2 | 0 | 0 |
| ML model | 5 | 2 | 3 | 1 |

| token | kind | stem | source | v2 | v3 |
| --- | --- | --- | --- | --- | --- |
| `debian11` | os / runtime / server / app / device | debian | train+spent | False | False |
| `windows10` | os / runtime / server / app / device | windows | train+spent | False | False |
| `ubuntu2004` | os / runtime / server / app / device | ubuntu | train+spent | False | False |
| `suse15sp5` | os / runtime / server / app / device | suse | - | True | True |
| `python310` | os / runtime / server / app / device | python | train+spent | False | False |
| `nodejs22` | os / runtime / server / app / device | nodejs | spent | False | False |
| `openjdk17` | os / runtime / server / app / device | openjdk | train+spent | False | False |
| `php83fpm` | os / runtime / server / app / device | php | train | False | False |
| `golang121` | os / runtime / server / app / device | golang | spent | False | False |
| `postgres15` | os / runtime / server / app / device | postgres | spent | False | False |
| `nginx124` | os / runtime / server / app / device | nginx | spent | False | False |
| `apache24` | os / runtime / server / app / device | apache | train | False | False |
| `android14` | os / runtime / server / app / device | android | spent | False | False |
| `ios17beta3` | os / runtime / server / app / device | ios | - | True | True |
| `cisco2960x` | network / hardware | cisco | train | False | False |
| `isr4331k9` | network / hardware | isr | - | True | True |
| `idrac9fw` | network / hardware | idrac | - | True | True |
| `aruba6300m` | network / hardware | aruba | - | True | True |
| `rtx3090ti` | network / hardware | rtx | - | True | True |
| `a100sxm4` | network / hardware | - | - | True | True |
| `xeon8380h` | network / hardware | xeon | - | True | True |
| `ed25519sk` | algorithm / curve / hash | - | - | True | True |
| `aes128gcm` | algorithm / curve / hash | aes | spent | True | False |
| `hmacsha512` | algorithm / curve / hash | hmacsha | spent | False | False |
| `prime256v1` | algorithm / curve / hash | prime | train | False | False |
| `sha256crypt` | algorithm / curve / hash | sha | train+spent | False | False |
| `pbkdf2sha1` | algorithm / curve / hash | pbkdf | spent | True | False |
| `inc0067733` | ticket / KB id | inc | spent | False | False |
| `chg0045512` | ticket / KB id | chg | spent | False | False |
| `qwen2vl7b` | ML model | qwen | spent | True | False |
| `llama318b` | ML model | llama | spent | True | False |
| `gemma29b` | ML model | gemma | - | True | True |
