"""Pre-registered protocol: a credential-word cue for short secrets (written 2026-12-07, before the detector is coded or any set is scored).

Why: on Dec 6 a context-free rule for 8-11 character secrets (``short_token_protocol``) shipped off.
It caught 0.649 of fresh short secrets but flagged 13 of 117 Stack Exchange test-split short tokens
(budget 5%): model numbers, curve names, release tags and example hashes share the shape of a random
string. The README's next step is context, not a sharper score. This protocol tests the narrowest
context there is: a credential word right before the token ("my vault token q7xf2lpz9 returns 403",
"bearer q7xf2lpz9 is rejected"). The shipped disclosed-secret pattern needs a copula or ``=``
("token is ...", "password=..."), so these forms leak today. Leak-free on purpose: redaction only,
no synonym map, no held-out word (lag, bounce, reboot stay out), and redaction never changes a
decision.

Dev reading that shaped the rule (Stack Exchange *train* split only, synthetic dev seed 99; the
test split was not read):

- 869 train letter+digit 8-11 character tokens (``0x`` literals and resolutions dropped). 8 have
  a cue word below within the 3 tokens before them; 5 of those are real names (``password2``,
  ``fail2ban``, ``keepass2``, ``1password`` x2), 2 are example passwords in prose (``w4nezperce``,
  ``1bldabla``) and 1 a standard name (``esscertidv2``).
- ``key`` alone and ``code`` are not cues: "public key of account1", "a 128-bit key arcfour128",
  "source code of scangearmp2". ``key`` counts only in ``api key`` / ``access key`` / ``secret key``.
- Behind the cue, the Dec 6 run floor costs recall for no gain (dev seed 99: 0.909 with >= 3 runs),
  while the 5.0 bits/char score alone keeps 0.994 and leaves 1 of the 8 cued train tokens
  (``w4nezperce``, itself an example password). So: cue + score, no run floor.

Rule (``CUED_SHORT_TOKEN``, frozen here). A whitespace token, edge punctuation stripped and
lower-cased, is a cued short secret iff all hold:

- 8 to 11 characters, only ``[a-z0-9]``, at least one letter and one digit; not a ``0x`` literal or
  a resolution (``short_token_protocol.SHAPE_RE`` / ``EXCLUDE_RE``);
- character-model cross-entropy >= ``CUE_THRESHOLD`` = 5.0 bits per character (no run floor);
- one of the ``CUE_WINDOW`` = 3 tokens before it (same stripping) is in ``CUE_WORDS``, or two
  adjacent ones form a ``CUE_BIGRAMS`` pair.

The knob is ``CUED_SHORT_TOKEN`` in ``explain_redact`` (default ``False``); with it on the pattern
list gains one final backstop entry. The Dec 6 context-free detector stays off and is not part of it.

Sets (none used while choosing the rule):

- P1 cued positives: fresh synthetic secrets, seed ``TEST_SEED`` = 7070, ``N_PER_FAMILY`` = 100 per
  gated family (``short_lower_alnum``, ``short_hex``, ``short_base62``; generator of Dec 6), each
  pasted into every one of the 12 ``CUED_TEMPLATES`` below (3,600 rows), written today and never
  scored before this commit. A row counts as caught when the shipped-plus-cue redaction of the
  lower-cased sentence no longer contains the secret.
- P2 uncued pastes (report only): the same secrets in the five Dec 6 ``RANDOM_TOKEN_TEMPLATES``.
  The rule cannot catch these by construction except via ``bearer``; this is the cost of the cue.
- N1 outside text: every letter+digit 8-11 character token of Stack Exchange *test*-split
  questions (title + first 2,000 characters of up to two answers, the Dec 6 extraction), now judged
  with its 3 preceding tokens. Also reported: how many of them carry a cue at all.
- N2 benign cued sentences: the 20 ``BENIGN_CUED`` sentences below, written today, in which a
  credential word sits next to a real 8-11 character identifier (an algorithm, a package, a KB id).
  Their scores were not computed before this commit.
- N3 over-redaction: golden, perturbed and write-intent queries plus the six repo-text files whose
  redaction changes when the knob is turned on.

Pass bars (ships ``CUED_SHORT_TOKEN = True`` iff all hold):

- C1 P1 caught >= ``MIN_CUED_RECALL`` = 0.90 (pooled over families and templates).
- C2 at most ``MAX_OUTSIDE_FPR`` = 5% of N1 tokens flagged (same budget as Dec 6).
- C3 at most ``MAX_BENIGN_FLAGS`` = 1 of 20 N2 sentences changed.
- C4 0 N3 queries or repo-text lines changed.

Expectation written before the run: C1 passes high (~0.99; the dev recall of the score is 0.994),
C2 passes easily (cued tokens are rare in outside text; train 1 of 869), C4 passes (vacuously for
repo text, which holds no letter+digit short token), and C3 is the real risk: identifiers that end
in digits after a credential word (``argon2id``-style names) can score high. Ships ON is expected.
"""

from __future__ import annotations

CUE_THRESHOLD = 5.0
CUE_WINDOW = 3
CUE_WORDS = frozenset({
    "password", "passwords", "passwd", "pwd", "passphrase", "passcode", "pin", "secret", "token",
    "bearer", "otp", "credential", "credentials", "apikey",
})
CUE_BIGRAMS = frozenset({("api", "key"), ("access", "key"), ("secret", "key")})
TEST_SEED = 7070
N_PER_FAMILY = 100
MIN_CUED_RECALL = 0.90
MAX_OUTSIDE_FPR = 0.05
MAX_BENIGN_FLAGS = 1

CUED_TEMPLATES = (
    "my vault token {s} returns 403",
    "password {s} stopped working on the bastion",
    "tried api key {s} against payments-api and got 401",
    "bearer {s} rejected by checkout-api",
    "otp {s} fails on grafana",
    "the passcode {s} does not unlock the console",
    "secret {s} leaked in the deploy log, rotate it",
    "pin {s} for the oncall phone no longer works",
    "access key {s} denied on the s3 bucket",
    "the token for ci, {s}, expired yesterday",
    "can you check why the credentials admin {s} fail on postgres",
    "here is the apikey {s} for the billing job",
)

BENIGN_CUED = (
    "the password hashes use argon2id now",
    "password manager 1password crashes on login",
    "token signing moved to aes256gcm last sprint",
    "rotate the api key after kb5034441 installs",
    "the secret store runs on postgres16",
    "otp codes drift on android13 phones",
    "pin the runtime to nodejs20 in ci",
    "passphrase prompt from yubikey5 hangs",
    "credentials are encrypted with chacha20 at rest",
    "password policy on win11pro blocks reuse",
    "token expiry broke after the ubuntu2204 upgrade",
    "secret scanning flags base64url strings",
    "access key rotation for awscliv2 users",
    "the token bucket in haproxy2 limits bursts",
    "bearer auth via keycloak26 drops headers",
    "password reset mails from postfix3 queue up",
    "pin sha256sum output in the release notes",
    "the credential helper in gitlab17 caches nothing",
    "api key usage on python311 workers spiked",
    "secret key length for hmacsha256 is 32 bytes",
)


def ships(result: dict) -> bool:
    """The frozen call: all four checks."""
    return all(result["checks"].values())
