"""Pre-registered protocol: the tightened cued short-token rule on fresh sets (written 2026-12-08, before the setting is coded or any new set is scored).

Why: on Dec 7 the credential-word cue (``short_cue_protocol``) shipped off. It caught 3,600 of 3,600
cued pastes but changed 4 of 20 benign cued sentences (argon2id, kb5034441, yubikey5, gitlab17; budget
1). The post-hoc grid (``short_cue_posthoc``) found a cell with cued recall 0.933 and 0 benign
identifiers over the floors: at least 3 letter / digit runs and >= 5.5 bits per character. That cell
was found *on the 20 sentences that had just failed*, so it was not picked. This protocol freezes
exactly that cell, then tests it once on sets written today that have never been scored. Leak-free
on purpose, as on Dec 7: redaction only, no synonym map, no held-out word added (lag, bounce, reboot
stay out), and redaction never changes a decision. Cue words, cue pairs and the window are Dec 7's,
unchanged.

Rule (``CUED_SHORT_TOKEN_V2``, frozen here). A whitespace token, edge punctuation stripped and
lower-cased, is redacted iff all hold:

- Dec 6 shape and exclusions (8-11 characters, ``[a-z0-9]`` only, a letter and a digit, not ``0x...``,
  not a resolution);
- at least ``V2_MIN_RUNS`` = 3 maximal letter / digit runs;
- character-model cross-entropy >= ``V2_THRESHOLD`` = 5.5 bits per character;
- Dec 7's cue: a ``CUE_WORDS`` word, or a ``CUE_BIGRAMS`` pair, among the 3 tokens before it.

The knob is ``CUED_SHORT_TOKEN_V2`` in ``explain_redact`` (default ``False``); the Dec 7 knob stays
off and the Dec 6 context-free detector stays out.

Sets:

- P1 cued positives: fresh synthetic secrets, seed ``V2_TEST_SEED`` = 8080 (Dec 6 used 6060, Dec 7
  7070), ``N_PER_FAMILY`` = 100 per gated family, pasted into Dec 7's 12 templates plus the 12
  ``NEW_TEMPLATES`` below (24 x 300 = 7,200 rows). Caught = the redacted lower-cased sentence no
  longer holds the secret.
- N1 outside text: the Dec 7 Stack Exchange test-split extraction (117 short tokens). Kept for
  continuity; it is known to be vacuous (0 of 117 has a cue), so it cannot fail this rule either.
- N2 fresh benign cued sentences: the 64 ``BENIGN_CUED_V2`` sentences below, written today, each with
  one real product / version / algorithm / model name or ticket / KB id of 8-11 characters and a
  credential word among the 3 tokens before it. Not scored before this commit; none of Dec 7's 20
  identifiers is reused.
- N2b report only: the 8 ``HASH_CUED`` sentences, a short commit hash after a credential word. Hex
  hashes are random by construction, so no character score can tell them from a secret; written down
  now so the run cannot be read as clean if they are redacted.
- N3 over-redaction: the 802 golden / perturbed / write-intent queries and repo-text lines of Dec 7.
- Spent (report only): Dec 7's 20 ``BENIGN_CUED`` sentences, on which this cell was chosen.

Pass bars (ships ``CUED_SHORT_TOKEN_V2 = True`` iff all hold):

- V1 P1 caught >= ``V2_MIN_CUED_RECALL`` = 0.90 (pooled).
- V2 at most 5% of N1 tokens flagged.
- V3 at most ``V2_MAX_BENIGN_FLAGS`` = 3 of the 64 N2 sentences changed (4.7%, Dec 7's 1-in-20 rate).
- V4 0 of the N3 queries / lines changed.

Expectation written before the run: V1 passes but not by much (the grid read 0.933 on seed 7070; the
run floor is what costs recall, and lower-cased base62 has few runs), V2 and V4 pass (vacuous / no
short tokens in repo text), and V3 is again the risk: ticket and KB ids (``inc0045821``,
``kb5031354``) are digit-heavy and Dec 7's kb5034441 scored 6.27, though they have only 2 runs and
the floor should drop them; ML model names with several runs (``qwen25coder``, ``llama370b``) are the
likely flags. Guess: 1-3 of 64 change, so V3 passes narrowly and it ships ON. N2b: most of the 8
hashes are expected to be redacted.
"""

from __future__ import annotations

V2_MIN_RUNS = 3
V2_THRESHOLD = 5.5
V2_TEST_SEED = 8080
N_PER_FAMILY = 100
V2_MIN_CUED_RECALL = 0.90
V2_MAX_OUTSIDE_FPR = 0.05
V2_MAX_BENIGN_FLAGS = 3

NEW_TEMPLATES = (
    "my password {s} no longer works on the vpn",
    "rotate token {s} before friday",
    "the api key {s} is hitting rate limits",
    "bearer {s} was copied into the ticket",
    "otp {s} expired before i typed it",
    "pin {s} locks the badge reader",
    "secret {s} was committed to the repo",
    "passcode {s} unlocks the backup console",
    "access key {s} belongs to the old service account",
    "credentials svc_backup {s} stopped working",
    "pwd {s} for the staging database",
    "apikey {s} returns unauthorized",
)

BENIGN_CUED_V2 = (
    # operating systems, servers, runtimes
    "the password field on fortios7 truncates long input",
    "token refresh on openssl3 builds is broken",
    "otp enrolment for iphone15 users needs faceid",
    "pin unlock on galaxys24 is slow after the update",
    "password sync to debian12 hosts failed overnight",
    "secret mounts on fedora39 need selinux labels",
    "credentials for mariadb11 replicas live in the vault",
    "password expiry on almalinux9 hosts is 90 days",
    "token auth for grafana10 dashboards is enabled",
    "bearer tokens from keycloak24 expire after five minutes",
    "passcode reset on ipadair5 devices needs mdm",
    "the apikey for mongodb7 atlas is in the team vault",
    "access key for openjdk21 build agents rotates weekly",
    "password complexity on server2022 domain controllers",
    "secret key in django42 settings changed",
    "token caching in springboot3 apps leaks memory",
    "credentials for tomcat10 manager are disabled",
    "pin python312 for the worker image",
    "pin dependencies to angular17 until the migration",
    "password prompts in ubuntu2404 desktop are new",
    "otp codes from nitrokey3 devices drift",
    "secret detection in gitleaks8 is noisy",
    "token validation in laravel11 middleware fails",
    "credential guard on windows11 blocks the old driver",
    "password reset for office365 accounts goes through the portal",
    "secret provider on openshift4 clusters is missing",
    "apikey usage from nodejs18 services spiked",
    "bearer auth through nginx125 proxies drops the header",
    "password hashes from mssql2019 need migrating",
    "token service on golang122 crashes at startup",
    "passwd changes on freebsd14 need a restart",
    "otp tokens on pixel8pro phones reset",
    "pwd prompt in powershell7 hangs",
    "credentials in ansible29 vault files are encrypted",
    "bearer header from haproxy28 is stripped",
    "credentials for rabbitmq313 users were reset",
    "password export from keepassxc27 is plain csv",
    "pin login on surfacepro9 fails after sleep",
    "password manager on x1carbon laptops is preinstalled",
    "secret scanning on epyc9654 runners is fast",
    "credentials on asa5525x firewalls rotate quarterly",
    # algorithms, curves, hash schemes
    "password storage with sha512crypt on legacy hosts",
    "secret key via pbkdf2hmac derivation is slow",
    "token signatures with secp256k1 are rejected",
    "passphrase protection with aes256cbc is weak",
    "password files with md5crypt hashes must go",
    "credential cache for kerberos5 tickets fills up",
    "token signing with secp384r1 keys",
    "password digests via blake2b512 in the tool",
    "secret key on secp521r1 curve",
    "token exchange with mlkem768 hybrid handshake",
    # tickets and patches
    "password reset in inc0045821 is done",
    "token leak in chg0031177 was handled last week",
    "the credential request ritm0042291 is approved",
    "password lockouts after kb5031354 installed",
    "credential prompts since kb5036893 rolled out",
    "otp outage in inc0051230 is closed",
    "pin change request ritm0039915 needs a manager",
    "token expiry problem prb0040125 reopened",
    # ML models
    "api key for mistral7b endpoint expired",
    "token limits on llama370b are lower",
    "token budget for qwen25coder runs out daily",
    "api key for whisperv3 transcription is shared",
    "token counts from gpt4turbo are off",
)

HASH_CUED = (
    "rolled back the token patch 9e4c7a1b",
    "password fix commit 3f9a2c1e",
    "secret scanner build 7b2e91d4 passed",
    "token regression from a41c0f9e",
    "credential helper sha 5d8e3b7a reverted",
    "otp bugfix 0c6f2e9d deployed",
    "apikey change in e7b19a4c",
    "bearer parsing fix 2a9d4e7f",
)


def ships(result: dict) -> bool:
    """The frozen call: all four checks."""
    return all(result["checks"].values())
