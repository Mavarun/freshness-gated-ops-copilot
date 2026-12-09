"""Pre-registered protocol: a known-name-stem vocabulary on top of the Dec 8 cued rule, on another fresh set (written 2026-12-09, before the vocabulary is built or any new set is scored).

Why: Dec 8's tightened cue rule (``short_cue_v2_protocol``: Dec 7's credential-word cue, >= 3 letter /
digit runs, >= 5.5 bits per character) caught 6,720 of 7,200 cued pastes but changed 6 of 64 fresh benign
cued sentences (budget 3): ``asa5525x``, ``pbkdf2hmac``, ``secp384r1``, ``secp521r1``, ``llama370b``,
``gpt4turbo``. The post-hoc grid showed that no run floor / threshold cell reaches both bars, so a sharper
character score cannot fix it. All six begin with a name stem (``secp``, ``llama``, ``gpt``, ``pbkdf``,
``asa``). This protocol adds one signal that knows names and tests it once on sets written today.

Leak-free on purpose, as on Dec 7 / Dec 8: redaction only, no synonym map, no held-out word (lag, bounce,
reboot stay out), and redaction never changes a decision. Cue words, cue pairs, window, run floor and
threshold are Dec 8's, unchanged.

Rule (``CUED_SHORT_TOKEN_V3``, frozen here). Dec 8's v2 rule, plus: a token whose *leading letter run*
(the maximal ``[a-z]+`` prefix; ``secp384r1`` -> ``secp``) is at least ``STEM_MIN_LEN`` = 3 letters and is
in ``NAME_STEMS`` is never redacted by this detector. Exact match of the whole leading run, not a prefix
test, so ``secpx`` is not covered by ``secp``.

Vocabulary (built by ``scripts/build_name_stems.py`` after this commit, from these sources only, by this
recipe, with no hand edits):

- Stack Exchange *train* split (the pinned raw pages, ``qa_translation.is_test`` false): every whitespace
  token of Dec 6's shape (8-11 characters, ``[a-z0-9]``, a letter and a digit, not excluded), same
  extraction as Dec 7's outside check; keep its leading letter run when >= 3 letters. The test split is
  never read for the vocabulary.
- The spent benign sets: Dec 7's 20 ``BENIGN_CUED`` and Dec 8's 64 ``BENIGN_CUED_V2`` identifiers, same
  stem recipe. (They are spent, so training on them is allowed; it also means they cannot be scored as
  evidence for this rule.)

The fresh benign set below is never read by the builder. Disclosure: before writing it, the author had seen
the 80 most frequent Stack Exchange train stems (``fail``, ``rtl``, ``windows``, ``sha``, ``secp``,
``ubuntu``, ``cisco``, ...) while sizing the vocabulary; the set was written to mirror Dec 8's mix of kinds,
not to hit or miss the vocabulary, but that is a soft leak and is reported as one.

Sets:

- P1 cued positives: fresh synthetic secrets, seed ``V3_TEST_SEED`` = 9090 (Dec 6 6060, Dec 7 7070, Dec 8
  8080), 100 per gated family, in Dec 7's 12 and Dec 8's 12 templates (24 x 300 = 7,200 rows).
- N1 outside text: the Dec 7 Stack Exchange test-split extraction (117 short tokens). Known vacuous (0 carry
  a cue); kept for continuity.
- N2 fresh benign cued sentences: the 64 ``BENIGN_CUED_V3`` below, written today, each with one real OS /
  runtime / server name, network or hardware model, algorithm / curve / hash scheme, ticket / KB id or ML
  model name of 8-11 characters and a credential word among the 3 tokens before it. None of Dec 7's 20 or
  Dec 8's 64 identifiers is reused.
- N3 over-redaction: the 802 golden / perturbed / write-intent queries and repo-text lines.
- Report only: Dec 8's 8 cued commit hashes; the spent Dec 7 / Dec 8 sets (0 changes expected: their stems
  are in the vocabulary); and an ablation with the Stack Exchange stems only (no spent-set stems), which is
  the cleaner read of how far a vocabulary learnt from outside text carries.

Pass bars (ships ``CUED_SHORT_TOKEN_V3 = True`` iff all hold):

- S1 P1 caught >= ``V3_MIN_CUED_RECALL`` = 0.90 (pooled).
- S2 at most 5% of N1 tokens flagged.
- S3 at most ``V3_MAX_BENIGN_FLAGS`` = 3 of the 64 N2 sentences changed (Dec 8's budget).
- S4 0 of the N3 queries / lines changed.

Expectation written before the run: S1 passes (a random token's whole leading run rarely equals a stem, so
recall should sit within 0.01 of Dec 8's 0.933), S2 and S4 pass (vacuous / no short tokens in repo text),
and S3 is the risk again: the vocabulary will cover common families (``sha``, ``secp``, ``llama``,
``windows``, ``cisco``) but not new ones (hardware part numbers like ``dl380g10`` / ``isr4331k9`` and
model names like ``mixtral8x7b`` / ``qwen2vl7b``). Guess: 3-6 of 64 change, so S3 fails narrowly and it
ships off; the Stack-Exchange-only ablation does worse.
"""

from __future__ import annotations

STEM_MIN_LEN = 3
V3_TEST_SEED = 9090
N_PER_FAMILY = 100
V3_MIN_CUED_RECALL = 0.90
V3_MAX_OUTSIDE_FPR = 0.05
V3_MAX_BENIGN_FLAGS = 3

BENIGN_CUED_V3 = (
    # operating systems, runtimes, servers, apps, devices
    "password aging on debian11 servers is off",
    "token renewal on centos79 nodes broke",
    "secret rotation for rockylinux9 runners is scripted",
    "password change on windows10 laptops prompts twice",
    "token cache on ubuntu2004 desktops is stale",
    "secret files in alpine319 images are world readable",
    "password sync on suse15sp5 hosts is delayed",
    "api key for python310 scripts fails to load",
    "token parsing in nodejs22 changed",
    "credentials for openjdk17 test agents expired",
    "secret store in dotnet8sdk images is empty",
    "password hashing in php83fpm pools is bcrypt",
    "token signing in golang121 binaries is slow",
    "password auth on postgres15 replicas uses scram",
    "credentials for mysql8036 replicas rotated",
    "password on redis724 sentinel nodes is required",
    "secret config in kafka370 brokers moved",
    "token auth to elastic8 clusters failed",
    "bearer forwarding in nginx124 configs is missing",
    "password files on apache24 hosts are readable",
    "secret values in terraform15 plans are masked",
    "token ttl on vault115 clusters is short",
    "token for kubectl129 contexts expired",
    "credentials store in docker25 desktop broke",
    "secret mounts in podman48 rootless containers",
    "token acl in consul117 agents denies reads",
    "password login on gitea121 is disabled",
    "password for pycharm2024 licence server",
    "password prompts in outlook2021 loop",
    "password manager in chrome120 autofills wrong",
    "passwords saved in firefox121 profiles sync",
    "pin screen on android14 tablets freezes",
    "otp autofill on ios17beta3 builds fails",
    "pin reset on galaxya54 phones needs the carrier",
    "passcode rules on ipados17 devices",
    "credentials plugin in jenkins2 lost entries",
    # network gear and hardware
    "password recovery on cisco2960x switches",
    "credentials on isr4331k9 routers expired",
    "secret key on ptx10008 chassis rotated",
    "password for dl380g10 ilo is default",
    "token login to idrac9fw consoles fails",
    "credentials for aruba6300m switches are shared",
    "password for unifiu6lr access points changed",
    "token throughput on rtx3090ti cards",
    "api key for a100sxm4 nodes has a quota",
    "secret scanning on xeon8380h hosts",
    # algorithms, curves, hash schemes
    "token signing with ed25519sk keys",
    "secret wrapping with aes128gcm is default",
    "secret key for hmacsha512 must be 64 bytes",
    "token signing on prime256v1 keys",
    "password hashes in bcrypt2b format",
    "password storage via sha256crypt",
    "token exchange using kyber1024 keys",
    "password hashing with pbkdf2sha1 is legacy",
    # tickets and patches
    "password unlock in inc0067733 done",
    "credential request req0012874 is waiting",
    "password prompts since kb5040442 loop",
    "token rotation chg0045512 scheduled",
    "secret leak ticket sec12093 closed",
    # ML models
    "token limits for mixtral8x7b are tight",
    "api key for phi3mini endpoint rotated",
    "token count on qwen2vl7b is high",
    "token budget for llama318b jobs",
    "api key for gemma29b serving",
)

KINDS = ((0, 36, "os / runtime / server / app / device"), (36, 46, "network / hardware"),
         (46, 54, "algorithm / curve / hash"), (54, 59, "ticket / KB id"), (59, 64, "ML model"))


def leading_stem(token: str) -> str | None:
    """The maximal leading ``[a-z]`` run of a lower-cased token if it has >= ``STEM_MIN_LEN`` letters."""
    i = 0
    while i < len(token) and "a" <= token[i] <= "z":
        i += 1
    return token[:i] if i >= STEM_MIN_LEN else None


def ships(result: dict) -> bool:
    """The frozen call: all four checks."""
    return all(result["checks"].values())
