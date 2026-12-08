# Cued short tokens, Dec 8: post-hoc reading (selects nothing; the 64 sentences are spent)

| kind | token | bits/char | runs | over both floors |
| --- | --- | ---: | ---: | --- |
| os / server / runtime | `fortios7` | 3.531 | 2 | False |
| os / server / runtime | `openssl3` | 4.677 | 2 | False |
| os / server / runtime | `iphone15` | 4.589 | 2 | False |
| os / server / runtime | `galaxys24` | 5.682 | 2 | False |
| os / server / runtime | `debian12` | 4.709 | 2 | False |
| os / server / runtime | `fedora39` | 5.097 | 2 | False |
| os / server / runtime | `mariadb11` | 4.427 | 2 | False |
| os / server / runtime | `almalinux9` | 4.279 | 2 | False |
| os / server / runtime | `grafana10` | 4.472 | 2 | False |
| os / server / runtime | `keycloak24` | 4.461 | 2 | False |
| os / server / runtime | `ipadair5` | 5.234 | 2 | False |
| os / server / runtime | `mongodb7` | 4.766 | 2 | False |
| os / server / runtime | `openjdk21` | 4.457 | 2 | False |
| os / server / runtime | `server2022` | 3.598 | 2 | False |
| os / server / runtime | `django42` | 5.109 | 2 | False |
| os / server / runtime | `springboot3` | 3.901 | 2 | False |
| os / server / runtime | `tomcat10` | 4.543 | 2 | False |
| os / server / runtime | `python312` | 4.368 | 2 | False |
| os / server / runtime | `angular17` | 4.271 | 2 | False |
| os / server / runtime | `ubuntu2404` | 4.45 | 2 | False |
| os / server / runtime | `nitrokey3` | 4.509 | 2 | False |
| os / server / runtime | `gitleaks8` | 4.578 | 2 | False |
| os / server / runtime | `laravel11` | 4.256 | 2 | False |
| os / server / runtime | `windows11` | 3.452 | 2 | False |
| os / server / runtime | `office365` | 3.559 | 2 | False |
| os / server / runtime | `openshift4` | 4.189 | 2 | False |
| os / server / runtime | `nodejs18` | 4.832 | 2 | False |
| os / server / runtime | `nginx125` | 5.002 | 2 | False |
| os / server / runtime | `mssql2019` | 3.519 | 2 | False |
| os / server / runtime | `golang122` | 4.855 | 2 | False |
| os / server / runtime | `freebsd14` | 4.797 | 2 | False |
| os / server / runtime | `pixel8pro` | 4.745 | 3 | False |
| os / server / runtime | `powershell7` | 4.102 | 2 | False |
| os / server / runtime | `ansible29` | 4.323 | 2 | False |
| os / server / runtime | `haproxy28` | 4.456 | 2 | False |
| os / server / runtime | `rabbitmq313` | 4.639 | 2 | False |
| os / server / runtime | `keepassxc27` | 4.988 | 2 | False |
| os / server / runtime | `surfacepro9` | 4.228 | 2 | False |
| os / server / runtime | `x1carbon` | 4.825 | 3 | False |
| os / server / runtime | `epyc9654` | 6.134 | 2 | False |
| os / server / runtime | `asa5525x` | 6.157 | 3 | True |
| algorithm / curve | `sha512crypt` | 4.663 | 3 | False |
| algorithm / curve | `pbkdf2hmac` | 5.846 | 3 | True |
| algorithm / curve | `secp256k1` | 5.436 | 4 | False |
| algorithm / curve | `aes256cbc` | 5.345 | 3 | False |
| algorithm / curve | `md5crypt` | 4.451 | 3 | False |
| algorithm / curve | `kerberos5` | 4.142 | 2 | False |
| algorithm / curve | `secp384r1` | 5.701 | 4 | True |
| algorithm / curve | `blake2b512` | 4.991 | 4 | False |
| algorithm / curve | `secp521r1` | 5.736 | 4 | True |
| algorithm / curve | `mlkem768` | 6.17 | 2 | False |
| ticket / KB id | `inc0045821` | 5.572 | 2 | False |
| ticket / KB id | `chg0031177` | 5.359 | 2 | False |
| ticket / KB id | `ritm0042291` | 5.289 | 2 | False |
| ticket / KB id | `kb5031354` | 6.462 | 2 | False |
| ticket / KB id | `kb5036893` | 6.14 | 2 | False |
| ticket / KB id | `inc0051230` | 4.977 | 2 | False |
| ticket / KB id | `ritm0039915` | 4.846 | 2 | False |
| ticket / KB id | `prb0040125` | 4.735 | 2 | False |
| ML model | `mistral7b` | 4.563 | 3 | False |
| ML model | `llama370b` | 5.787 | 3 | True |
| ML model | `qwen25coder` | 4.836 | 3 | False |
| ML model | `whisperv3` | 4.025 | 2 | False |
| ML model | `gpt4turbo` | 5.504 | 3 | True |

| min runs | threshold | cued recall (seed 8080) | benign identifiers over the floors (of 64) |
| ---: | ---: | ---: | ---: |
| 0 | 5.0 | 0.9967 | 20 |
| 0 | 5.5 | 0.9700 | 12 |
| 0 | 6.0 | 0.8267 | 5 |
| 0 | 6.5 | 0.4700 | 0 |
| 0 | 7.0 | 0.0767 | 0 |
| 2 | 5.0 | 0.9967 | 20 |
| 2 | 5.5 | 0.9700 | 12 |
| 2 | 6.0 | 0.8267 | 5 |
| 2 | 6.5 | 0.4700 | 0 |
| 2 | 7.0 | 0.0767 | 0 |
| 3 | 5.0 | 0.9567 | 8 |
| 3 | 5.5 | 0.9333 | 6 |
| 3 | 6.0 | 0.8000 | 1 |
| 3 | 6.5 | 0.4500 | 0 |
| 3 | 7.0 | 0.0700 | 0 |
| 4 | 5.0 | 0.7067 | 3 |
| 4 | 5.5 | 0.7000 | 2 |
| 4 | 6.0 | 0.6300 | 0 |
| 4 | 6.5 | 0.3633 | 0 |
| 4 | 7.0 | 0.0600 | 0 |
| 5 | 5.0 | 0.4967 | 0 |
| 5 | 5.5 | 0.4967 | 0 |
| 5 | 6.0 | 0.4467 | 0 |
| 5 | 6.5 | 0.2700 | 0 |
| 5 | 7.0 | 0.0333 | 0 |

Cells with recall >= 0.90 and <= 3 benign over the floors: 0
