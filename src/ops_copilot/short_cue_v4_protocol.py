"""Pre-registered protocol: a version-shape exclusion on top of the Dec 8 cued rule, on another fresh set (written 2026-12-10, before the detector is coded or any new set is scored).

Why: Dec 9's stem vocabulary removed 4 of v2's 14 flags on a fresh set (S3 10 of 64, budget 3) because a
list cannot reach unseen name families (missing mass 0.207). Dec 9's weakness named the next signal: a
*version shape* (a word-like stem, a short digit run, an optional short suffix), which needs no list.

Leak-free on purpose, as on Dec 7-9: redaction only, no synonym map, no held-out word (lag, bounce, reboot
stay out), and redaction never changes a decision. Cue words, cue pairs, window, run floor (3) and threshold
(5.5 bits/char) are Dec 8's, unchanged. The Dec 9 stem vocabulary is *not* part of this rule (report only).

Rule (``CUED_SHORT_TOKEN_V4``, frozen here; the cell was picked by ``short_cue_v4_design`` on spent data
only, by a selection rule fixed before that grid ran). Dec 8's v2 rule, plus: a token that matches
``VERSION_SHAPE`` (``^([a-z]{2,})(\\d{1,5})([a-z]{1,2})\\d{0,1}$``: a letter stem of >= 2, one digit run of
1-5, a 1-2 letter suffix, at most one trailing digit) **and** whose stem scores below ``STEM_MAX_BITS`` = 4.5
bits per character under the shipped character model is never redacted by this detector.

Sets:

- P1 cued positives: fresh synthetic secrets, seed ``V4_TEST_SEED`` = 10101 (6060, 7070, 8080, 9090 and the
  design seed 424242 are spent), ``N_PER_FAMILY`` = 300 per gated family (900 secrets) in the 24 cued
  templates of Dec 7 / Dec 8 (21,600 rows). Changed from 100 on purpose: the design margin over the 0.90 bar
  is about 0.006 and with 300 secrets one binomial standard error is about 0.017, so S1 would be a coin
  flip on sampling noise alone; 900 secrets bring it to about 0.010. Fixed before any secret was drawn.
- N1 outside text: the Dec 7 Stack Exchange test-split extraction (117 short tokens). Known vacuous; kept.
- N2 fresh benign cued sentences: the 64 ``BENIGN_CUED_V4`` below, written today before any detector run on
  them, mirroring the Dec 8 / Dec 9 mix of kinds (36 OS / runtime / server / app / device, 10 network /
  hardware, 8 algorithm / curve / scheme, 5 ticket / KB id, 5 ML model), each with a credential word among
  the 3 tokens before the identifier and none of the 148 spent identifiers reused. Written as plausible real
  names, version-shaped or not, not to hit or miss the shape; the author knew the shape when writing them,
  which is disclosed as a soft leak.
- N3 over-redaction: the 802 golden / perturbed / write-intent queries and repo-text lines.
- Report only: Dec 8's 8 cued commit hashes; v2 and Dec 9's v3 on the same fresh sets; v4 plus Dec 9's stem
  vocabulary (union of both exclusions); and the spent sets (Dec 7-9), which chose the cell.

Pass bars (ships ``CUED_SHORT_TOKEN_V4 = True`` iff all hold):

- S1 P1 caught >= ``V4_MIN_CUED_RECALL`` = 0.90 (pooled).
- S2 at most 5% of N1 tokens flagged.
- S3 at most ``V4_MAX_BENIGN_FLAGS`` = 3 of the 64 N2 sentences changed.
- S4 0 of the N3 queries / lines changed.

Expectation written before the run: S2 / S4 pass. S1 is a risk: design recall 0.906, so the fresh seed could
land either side of 0.90. S3 is the bigger risk: the selected cell still leaves 10 of 148 spent identifiers
flagged (6.8%), which projects to about 4 of 64, and it cannot touch names with long suffixes (``gpt4turbo``,
``ios17beta3``), 1-letter stems (``a100sxm4``) or non-word stems (``rtx3090ti``). Guess: S3 3-6 of 64,
so it most likely ships off.
"""

from __future__ import annotations

import re

V4_TEST_SEED = 10101
N_PER_FAMILY = 300
V4_MIN_CUED_RECALL = 0.90
V4_MAX_OUTSIDE_FPR = 0.05
V4_MAX_BENIGN_FLAGS = 3
VERSION_SHAPE = re.compile(r"^([a-z]{2,})(\d{1,5})([a-z]{1,2})\d{0,1}$")
STEM_MAX_BITS = 4.5

BENIGN_CUED_V4 = (
    # operating systems, runtimes, servers, apps, devices
    "password expiry on fedora41ws workstations is ninety days",
    "token refresh on amzn2023 hosts fails at boot",
    "password policy for win11ent laptops changed",
    "keychain password on macos14beta builds resets",
    "secret files under netbsd10 jails are readable",
    "password change on opensuse15 desktops loops",
    "credentials for openbsd75 relays rotated",
    "api key in python313t venv is not picked up",
    "secret handling in ruby33dev images is broken",
    "password module for perl5380 is deprecated",
    "token client in node20lts services leaks memory",
    "keystore password for java21u3 agents expired",
    "credentials realm on tomcat101 servers is wrong",
    "secret config for jetty12ee10 apps",
    "password for varnish75 admin page is shared",
    "token auth in traefik30 middleware fails",
    "secret discovery in envoy131 sidecars is slow",
    "password auth on mongodb70 replicas is scram",
    "credentials for mariadb114 replicas rotated",
    "password for cassandra5 nodes is default",
    "token login on activemq6 brokers expired",
    "secret acl on zookeeper38 ensemble",
    "api key for grafana11 dashboards revoked",
    "token for jira9lts automation expired",
    "password reset on confluence8 is broken",
    "token scopes in gitlab16ee runners changed",
    "vault password for salt3007 playbooks",
    "token for argocd29 sync is invalid",
    "token on rke2v128 nodes rotated",
    "secret for authelia48 clients is stale",
    "password prompt in teams2025 desktop loops",
    "password sync for m365apps accounts is delayed",
    "token in vscode190 extensions expired",
    "passcode on iphone15pro devices keeps resetting",
    "pin unlock on pixel8apro phones fails",
    "passcode policy on watchos10 devices",
    # network gear and hardware
    "password recovery on c9300l48 switches",
    "credentials on n9k93180yc leaf switches expired",
    "admin password for pa3220fw firewalls rotated",
    "password for dl360g11 ilo is unset",
    "credentials for ucsc220m6 cimc are shared",
    "password on ds920plus nas is weak",
    "secret scanning on epyc9654p hosts",
    "api key for h100pcie nodes has a quota",
    "token throughput on ryzen7950x builders",
    "password recovery on qfx5120x spines",
    # algorithms, curves, schemes
    "secret key for blake3xof must be 32 bytes",
    "token exchange using x25519kem keys",
    "token signing with rsa4096pss keys",
    "token signing on p384sha384 profiles",
    "secret wrapping with aes256siv is default",
    "token exchange using mlkem1024 keys",
    "password hashing with scrypt16k is slow",
    "token signing with dilithium3 keys",
    # tickets and patches
    "password unlock in inc0091245 done",
    "credential request ritm004417 is waiting",
    "password problem prb0003391 is open",
    "password prompts since kb5039212 loop",
    "token issue sr2024118 escalated",
    # ML models
    "token limits for ministral8b are tight",
    "api key for phi35moe endpoint rotated",
    "token count on yi34bchat is high",
    "token budget for falcon40b jobs",
    "api key for flant5xl serving",
)

KINDS = ((0, 36, "os / runtime / server / app / device"), (36, 46, "network / hardware"),
         (46, 54, "algorithm / curve / scheme"), (54, 59, "ticket / KB id"), (59, 64, "ML model"))


def ships(result: dict) -> bool:
    """The frozen call: all four checks."""
    return all(result["checks"].values())
