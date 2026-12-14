"""Pre-registered protocol: a right-context (plural head noun) veto on top of the Dec 8 cued rule, on fresh sets (written 2026-12-14, before the detector is coded or any new set is scored).

Why: five fresh benign sets have failed (Dec 7-10 token features, Dec 13 left context). Dec 13's weakness named the
last untested signal, the words *after* the token, and said: if this fails too, stop the series and keep cued short
secrets out of scope. This is that test. The design reading (``short_cue_v6_design``, spent data only) picked the
cell; on real Stack Exchange text 0 of 10 cued short tokens sit before a plural head noun, so as on Dec 13 the
*frame mix* of the fresh sets is fixed here in advance instead of being left to the author's habit.

Leak-free on purpose, as on Dec 7-13: redaction only, no synonym map, no held-out word (lag, bounce, reboot stay
out), and redaction never changes a decision. Cue words, cue pairs, window, run floor (3) and threshold (5.5
bits/char) are Dec 8's, unchanged.

Rule (``CUED_SHORT_TOKEN_V6``, frozen here; the cell was picked on spent data by a selection rule fixed before the
grid ran): Dec 8's v2 rule, plus: a token is never redacted by this detector when the word right after it (the
detector's tokenisation) is plural-shaped (``[a-z]+s``, >= ``MIN_PLURAL_LEN`` = 4 letters, not ending ss / us / is)
and the word after that is not an argument opener (``ARG_CORE``, a digit, or an ``-ly`` / ``-ing`` / ``-ed``
word; the end of the text is not an argument). No vocabulary of names, no token feature, no left context.

Sets:

- P1 cued positives: fresh synthetic secrets, seed ``V6_TEST_SEED`` = 14141 (6060, 7070, 8080, 9090, 10101, 13131
  and the design seed 424242 are spent), 300 per gated family (900 secrets) in the 24 Dec 7 / Dec 8 cued templates
  (21,600 rows). The design showed the rule suppresses none of them: S1 checks nothing broke.
- P3 fresh paste templates (the rule's cost on secrets): the 24 ``FRESH_TEMPLATES_V6`` below, with a quota fixed
  before writing: 8 where the word right after the secret is plural-shaped (a 3rd-person verb, the overlap the
  design names), 8 where the secret ends the text, 8 with anything else after it. Same 900 secrets (21,600 rows).
- N1 outside text: the Dec 7 Stack Exchange test-split extraction (117 short tokens). Known vacuous; kept.
- N2 fresh benign cued sentences: the 64 ``BENIGN_CUED_V6`` below, with a frame quota fixed before writing: 32 with
  a plural-shaped word right after the identifier (the frame the rule keys on, whatever follows it) and 32 without
  (a singular noun, a copula, a past-tense verb, a time word, the end), each half with the Dec 8-13 mix of kinds
  (18 OS / runtime / server / app / device, 5 network / hardware, 4 algorithm / scheme, 3 ticket / KB id, 2 ML
  model). A credential word is among the 3 tokens before each identifier, and none of the 276 spent identifiers is
  reused. Soft leak, disclosed: the author knew the rule when writing N2 and P3.
- N3 over-redaction: the 802 golden / perturbed / write-intent queries and repo-text lines.
- Report only: Dec 8's 8 cued commit hashes; v2 on the same sets; N2 by frame; P3 by quota group; the spent sets.

Pass bars (ships ``CUED_SHORT_TOKEN_V6 = True`` iff all hold; Dec 13's bars unchanged):

- S1 P1 caught >= 0.90 (pooled).
- S2 at most 5% of N1 tokens flagged.
- S3 at most 3 of the 64 N2 sentences changed.
- S4 0 of the N3 queries / lines changed.
- S5 on P3, v6 recall >= v2 recall - 0.05.

Expectation written before the run: S1, S2, S4 pass. S3 fails: the rule can only act on the plural half, and on
the spent sets 19 of 47 v2 flags had no plural after them, so the other half should keep about v2's rate (5-8 of
32), plus plural-half sentences whose plural is followed by an ``-ed`` verb. S5 is at risk: a 3rd-person verb
followed by a non-argument (``expires tonight``) loses its secrets. Guess: S3 5-10 of 64, S5 loss 0.05-0.15;
ships off. If so, the series ends: right context, like left context, only covers one frame, and the frames left
over are the ones the token and its neighbours cannot separate.
"""

from __future__ import annotations

V6_TEST_SEED = 14141
N_PER_FAMILY = 300
V6_MIN_CUED_RECALL = 0.90
V6_MAX_OUTSIDE_FPR = 0.05
V6_MAX_BENIGN_FLAGS = 3
V6_MAX_FRESH_TEMPLATE_LOSS = 0.05
ARG_LIST = "wide"
MIN_PLURAL_LEN = 4

FRESH_TEMPLATES_V6 = (
    # --- quota: plural-shaped word right after the secret (8) ---
    "my gitlab token {s} expires tonight",
    "vpn password {s} works again",
    "the api key {s} grants admin",
    "otp {s} shows as invalid",
    "pin {s} opens the side door",
    "bearer {s} gets 403 from the gateway",
    "the root password {s} seems wrong",
    "secret {s} matches the vault entry",
    # --- quota: the secret ends the text (8) ---
    "the wifi password is {s}",
    "here is my token {s}",
    "temp pin: {s}",
    "new api key {s}",
    "set the admin password to {s}.",
    "slack bot token {s}",
    "backup passphrase = {s}",
    "credentials are svc_ci and {s}",
    # --- quota: anything else after the secret (8) ---
    "use token {s} until friday",
    "password {s} was rotated this morning",
    "secret key {s} and its id leaked",
    "otp code {s} expired after a minute",
    "api key {s} for the analytics account",
    "pin {s} but only for the lab door",
    "ssh password {s}, please change it",
    "token {s} from the ci log",
)
TEMPLATE_GROUPS = ((0, 8, "plural-shaped after"), (8, 16, "end of text"), (16, 24, "other after"))

BENIGN_CUED_V6 = (
    # --- frame: plural-shaped word right after the identifier (32) ---
    # operating systems, runtimes, servers, apps, devices (18)
    "password expiry on alma10ws laptops is short",
    "token refresh breaks fedora43 builders",
    "secret rotation for memcd16x caches is manual",
    "password login on rhel102ws desktops hangs",
    "api key for traefik35 routers expired",
    "credentials on envoy134 sidecars are shared",
    "token auth for kafka41rc brokers fails",
    "secret mounts in crio133rc pods fail",
    "password policy on win2025dc servers changed",
    "otp prompt on ipados19 tablets loops",
    "token cache in node24lts images is stale",
    "password field in thunder140 clients crashes",
    "credentials for mariadb118 replicas rotated",
    "secret sync uses nomad110 agents",
    "token checks in linkerd218 proxies fail",
    "password reset on macos26b laptops fails",
    "api key on argocd31 runners is masked",
    "pin unlock on pixel10pro phones fails",
    # network gear and hardware (5)
    "password recovery on mx10008r routers",
    "credentials expired on pa5450fw firewalls",
    "admin password for dl380g12 servers is unset",
    "token throughput on gb200nvl72 nodes",
    "password for ds1823xs units is weak",
    # algorithms, schemes (4)
    "token signing with ecdsap384 keys",
    "secret wrapping uses xchacha20 keys",
    "password hashing with scrypt32k settings is default",
    "token exchange with x448mlkem keys",
    # tickets and patches (3)
    "token errors from inc2209914 logs",
    "secret alerts follow kb5052093 patches",
    "password changes in chg0057731 tasks",
    # ML models (2)
    "token limits for gemma3n4b endpoints are tight",
    "api key for qwen25vl7 deployments rotated",
    # --- frame: no plural-shaped word right after the identifier (32) ---
    # operating systems, runtimes, servers, apps, devices (18)
    "password manager keepass30 crashed on start",
    "token service authelia49 restarted overnight",
    "password reset broke debian14 login",
    "secret store infisical3 is sealed",
    "the password tool vaultwdn19 is slow",
    "otp app aegis310 lost its codes",
    "token issuer zitadel27 is down",
    "password vault psono410 needed an upgrade",
    "api key broke kibana90 dashboard",
    "credentials broke pgsql18rc replication",
    "token cache valkey81 is fine",
    "password sync uses ldap26ds today",
    "secret scanner gitleaks9 flagged it",
    "passcode screen wearos601 showed twice",
    "password prompt in webex2026 froze",
    "token agent buildkite3 lost its key",
    "the password backend is openbao24",
    "pin entry app duomobile4 froze",
    # network gear and hardware (5)
    "password reset bricked srx5800e firmware",
    "credentials leaked from n3k3172pq config",
    "password reset on ast2700bmc failed",
    "token throughput hit h20pcie96 ceiling",
    "secret storage uses fido2key5 slot",
    # algorithms, schemes (4)
    "token signing uses mldsa65pk today",
    "secret wrapping needs aes256kwp mode",
    "password hashing uses argon2id19 by default",
    "token mac uses hmacsha384 internally",
    # tickets and patches (3)
    "password ticket ritm0061204 is waiting",
    "token bug sec2026207 reopened",
    "secret exposure kb5053611 fixed it",
    # ML models (2)
    "token budget hit llama4mav ceiling",
    "api key gates mixtral8x7 access",
)

FRAMES = ((0, 32, "plural after"), (32, 64, "other after"))
KINDS = ((0, 18), (18, 23), (23, 27), (27, 30), (30, 32))  # within each frame half


def ships(result: dict) -> bool:
    """The frozen call: all five checks."""
    return all(result["checks"].values())
