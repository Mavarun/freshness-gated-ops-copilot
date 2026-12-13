"""Pre-registered protocol: a preposition-context exclusion on top of the Dec 8 cued rule, on fresh sets (written 2026-12-13, before the detector is coded or any new set is scored).

Why: four token features failed four fresh benign sets (Dec 7-10). Dec 10's weakness named context as the next
signal. The design reading (``short_cue_v5_design``, spent data only) found every one of the 36 spent v2 flags
right after a preposition and no spent paste template with one there; but on real Stack Exchange text only 1 of
10 cued short tokens follows a preposition, so the author-written sets over-represent the frame the rule keys on.
This protocol therefore fixes the *frame mix* of the fresh benign set in advance instead of letting the author's
habit decide it, and adds fresh paste templates so the rule's cost on secrets is measured on phrasing it was not
picked on.

Leak-free on purpose, as on Dec 7-10: redaction only, no synonym map, no held-out word (lag, bounce, reboot stay
out), and redaction never changes a decision. Cue words, cue pairs, window, run floor (3) and threshold (5.5
bits/char) are Dec 8's, unchanged.

Rule (``CUED_SHORT_TOKEN_V5``, frozen here; the cell was picked on spent data by a selection rule fixed before the
grid ran): Dec 8's v2 rule, plus: a token whose word right before it (the detector's tokenisation: whitespace
runs, edge punctuation stripped, lower-cased) is in ``CONTEXT_PREPS`` = {on, for, in, with, from, via, using} is
never redacted by this detector. ``to`` and ``as`` are excluded a priori. No vocabulary of names, no token feature.

Sets:

- P1 cued positives: fresh synthetic secrets, seed ``V5_TEST_SEED`` = 13131 (6060, 7070, 8080, 9090, 10101 and
  the design seed 424242 are spent), ``N_PER_FAMILY`` = 300 per gated family (900 secrets) in the 24 spent cued
  templates (21,600 rows). The rule cannot change these rows unless a template has a preposition before the
  secret, and none has: S1 checks nothing broke, not the rule's cost.
- P3 fresh paste templates (the rule's cost on secrets): the 24 ``FRESH_TEMPLATES_V5`` below, written today as
  plausible ways people paste a secret, with the same 900 secrets (21,600 rows). Not all are cued for any arm
  (``ssh password for the jump host: {s}`` puts the cue out of the window); that is part of the reading. 4 of the
  24 have a preposition right before the secret as written (2 ``to``, 1 ``from``, 1 ``with``).
- N1 outside text: the Dec 7 Stack Exchange test-split extraction (117 short tokens). Known vacuous; kept.
- N2 fresh benign cued sentences: the 64 ``BENIGN_CUED_V5`` below, with a frame quota fixed before writing:
  32 with a preposition right before the identifier (the frame of every earlier set) and 32 without one (a verb,
  a noun compound, a copula, a label), each half with the Dec 8-10 mix of kinds (18 OS / runtime / server / app /
  device, 5 network / hardware, 4 algorithm / scheme, 3 ticket / KB id, 2 ML model). A credential word is among
  the 3 tokens before each identifier, and none of the 212 spent identifiers is reused. Soft leak, disclosed:
  the author knew the rule when writing both N2 and P3.
- N3 over-redaction: the 802 golden / perturbed / write-intent queries and repo-text lines.
- Report only: Dec 8's 8 cued commit hashes; v2 on the same sets; N2 by frame (prep / other); the spent sets.

Pass bars (ships ``CUED_SHORT_TOKEN_V5 = True`` iff all hold):

- S1 P1 caught >= ``V5_MIN_CUED_RECALL`` = 0.90 (pooled).
- S2 at most 5% of N1 tokens flagged.
- S3 at most ``V5_MAX_BENIGN_FLAGS`` = 3 of the 64 N2 sentences changed.
- S4 0 of the N3 queries / lines changed.
- S5 on P3, v5 recall >= v2 recall - ``V5_MAX_FRESH_TEMPLATE_LOSS`` (0.05).

Expectation written before the run: S1, S2, S4 pass. S3 most likely fails: if v2 flags about a quarter of each
half (as on Dec 8-10), the rule removes the prep-half flags but leaves about 8 in the other half, against a budget
of 3. S5 is at risk: the ``from`` and ``with`` templates lose their secrets, about 2 / 24 x 0.9 = 0.075 of
recall, over the 0.05 allowance. Guess: S3 5-10 of 64, S5 loss 0.06-0.08; ships off. What it would show if so:
the context signal removes the frame the earlier sets were made of, and the remaining problem is the frames
real text actually uses.
"""

from __future__ import annotations

V5_TEST_SEED = 13131
N_PER_FAMILY = 300
V5_MIN_CUED_RECALL = 0.90
V5_MAX_OUTSIDE_FPR = 0.05
V5_MAX_BENIGN_FLAGS = 3
V5_MAX_FRESH_TEMPLATE_LOSS = 0.05
CONTEXT_PREPS = frozenset({"on", "for", "in", "with", "from", "via", "using"})
CONTEXT_REACH = 1

FRESH_TEMPLATES_V5 = (
    "ssh password for the jump host: {s}",
    "new token: {s}",
    "reset the token to {s} and retry",
    "the db password is now {s}",
    "login with token {s} fails on jenkins",
    "otp from the app, {s}, was rejected",
    "use password {s} for the wifi",
    "api key (prod) {s} is revoked",
    "password changed from {s} last week",
    "temporary password {s} from the helpdesk",
    "the old token {s} still works on staging",
    "credentials: deploy / {s}",
    "logged in with password {s} yesterday",
    "secret replaced with {s} after the leak",
    "passcode {s} for the safe in room 2",
    "pin changed to {s} this morning",
    "my bearer {s} keeps getting 401",
    "password {s} has a trailing space",
    "the secret key {s} goes into the env file",
    "token={s}",
    "apikey {s} works locally but not in ci",
    "passphrase {s} unlocks the gpg key",
    "please revoke credential {s} today",
    "otp was {s} but it expired",
)

BENIGN_CUED_V5 = (
    # --- frame: preposition right before the identifier (32) ---
    # operating systems, runtimes, servers, apps, devices (18)
    "password expiry on rocky95ws hosts is short",
    "token refresh on centos10s builders fails",
    "secret rotation for valkey80rc caches is manual",
    "password reset on ubuntu2510 desktops hangs",
    "api key for nginx127 upstreams expired",
    "credentials for haproxy31 stats page are shared",
    "token auth in strimzi045 brokers is off",
    "secret mounts in podman52 pods fail",
    "password login on sles16sp1 hosts is disabled",
    "otp prompt on android15 tablets loops",
    "token cache in dotnet9sdk images is stale",
    "password field in outlook2024 crashes",
    "credentials for pgsql17beta replicas rotated",
    "secret sync from vault119 agents is slow",
    "token validation in istio124 gateways fails",
    "password policy for ad2025ds forests changed",
    "api key with terraform19 runs is masked",
    "pin reset on galaxys25u phones fails",
    # network gear and hardware (5)
    "password recovery on ex4400mp switches",
    "credentials on fg1000fw appliances expired",
    "admin password for r750xs16 idrac is unset",
    "token throughput on mi300xoam nodes",
    "password for synology923 nas is weak",
    # algorithms, schemes (4)
    "token signing with ecdsap256 keys",
    "secret wrapping with chacha8poly is slow",
    "password hashing with argon2d19 is default",
    "token exchange using mlkem768x keys",
    # tickets and patches (3)
    "password reset in chg0042211 approved",
    "token issue under inc1107734 closed",
    "secret alert from kb5048667 patch",
    # ML models (2)
    "token limits for mistral7bv3 are tight",
    "api key for qwen3coder endpoint rotated",
    # --- frame: no preposition right before the identifier (32) ---
    # operating systems, runtimes, servers, apps, devices (18)
    "password manager keepassxc28 crashes on start",
    "token service authentik25 restarts nightly",
    "password reset broke debian13 logins",
    "secret store openbao23 is sealed",
    "the password tool bitwarden25 syncs slowly",
    "otp app freeotp22 lost its codes",
    "token issuer keycloak25 is down",
    "password vault passbolt45 needs an upgrade",
    "api key broke grafana12 alerts",
    "credentials broke mysql84lts replication",
    "token cache redis8ce is fine",
    "password sync uses ldap25ds now",
    "secret scanner trufflehog3 flags it",
    "passcode screen watchos11 shows twice",
    "password prompt teams2026 loops",
    "token agent jenkins2479 lost its key",
    "the password backend is vault118",
    "pin entry app yubiauth7 hangs",
    # network gear and hardware (5)
    "password reset bricked srx4600b firewalls",
    "credentials leaked nexus9336c configs",
    "password resets ast2600bmc controllers",
    "token throughput hits h200sxm5 limits",
    "secret storage uses tpm20chip slots",
    # algorithms, schemes (4)
    "token signing uses slhdsa128s keys",
    "secret wrapping needs aes192kw keys",
    "password hashing uses bcrypt12r rounds",
    "token mac uses poly1305aes tags",
    # tickets and patches (3)
    "password ticket ritm0058812 waits",
    "token bug sec2026114 reopened",
    "secret exposure kb5051987 fixes it",
    # ML models (2)
    "token budget hits llama4scout limits",
    "api key gates deepseekv3 calls",
)

FRAMES = ((0, 32, "preposition before"), (32, 64, "other frame"))
KINDS = ((0, 18), (18, 23), (23, 27), (27, 30), (30, 32))  # within each frame half


def ships(result: dict) -> bool:
    """The frozen call: all five checks."""
    return all(result["checks"].values())
