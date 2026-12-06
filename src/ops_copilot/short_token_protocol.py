"""Pre-registered protocol: short format-free secrets, 8-11 characters (written 2026-12-06, before the detector is coded or any arm is scored on the test sets).

Why: the README's open weakness "secrets with no recognizable format are untouched" is, for
pasted tokens, a length gap. ``secret_entropy.RANDOM_TOKEN`` only looks at tokens of 12+
characters (``MIN_LEN``), so a pasted 8-11 character random id or generated password with no
credential noun in front (``can you check why q7xf2lpz9 fails``) stays in the trace. This is a
leak-free angle on purpose: it touches redaction only, uses no synonym map and no held-out word
(lag, bounce, reboot, ... stay out), and redaction never changes a decision.

Dev reading that shaped the rule (Stack Exchange *train* split only, synthetic dev seeds 5 / 99):
the character model alone cannot separate short secrets from real short ops tokens. At 5.0 bits
per character it flags 38% of the 1,012 letter+digit 8-11 character train tokens, which are
mostly hardware model numbers (``rtl8723be``), KB numbers, screen resolutions and hex literals.
Those have few letter / digit alternations; random strings have many. Hence a structural run
count on top of the score.

Rule (``SHORT_RANDOM_TOKEN``, frozen here). A whitespace token, edge punctuation stripped and
lower-cased, is a short random token iff all hold:

- 8 to 11 characters, only ``[a-z0-9]``, at least one letter and at least one digit;
- not a hex literal (``0x...``) and not a resolution / size (``1920x1080``, ``720x482px``);
- at least ``MIN_RUNS`` = 4 maximal letter / digit runs (``q7xf2lpz9`` has 6, ``rtl8723be`` 3);
- character-model cross-entropy (``secret_entropy.default_model``) >= ``SHORT_THRESHOLD`` = 5.0
  bits per character.

Tokens of 12+ characters keep the shipped detector. The knob is ``RANDOM_TOKEN_SHORT`` in
``explain_redact`` (default ``False``); with it on the pattern list gains one final entry.

Sets (none used while choosing the rule):

- Positives: fresh synthetic secrets (never real), seed ``TEST_SEED`` = 6060, ``N_PER_FAMILY`` =
  300 per family of length 8-11 drawn uniformly, lower-cased (queries are lower-cased before
  parsing), redrawn until they hold a letter and a digit: ``short_lower_alnum``, ``short_hex``,
  ``short_base62``. ``short_symbols`` (base62 plus ``!#$%^&*~+=``) is report-only: the
  alphanumeric-only rule misses it by construction.
- N1 repo text: every 8-11 character token of the six repo-text files ``secret_entropy_eval``
  already uses (ops documents, golden, perturbed, both write-intent evals, fresh synonym set).
- N2 outside text: every letter+digit 8-11 character token of Stack Exchange *test*-split
  questions (``qa_translation.is_test``), title plus the first 2,000 characters of up to two
  answers, from the pinned raw pages (local; artifact committed). Hex commit ids and UUID
  fragments there count as false positives too (conservative).
- N3 over-redaction: golden, perturbed and write-intent queries whose redacted query changes
  when the knob is turned on.

Pass bars (ships ``RANDOM_TOKEN_SHORT = True`` iff all hold):

- S1 pooled recall over the three alphanumeric families >= ``MIN_RECALL`` = 0.60.
- S2 0 flagged tokens in N1.
- S3 at most ``MAX_OUTSIDE_FPR`` = 5% of N2 tokens flagged. Redaction touches traces only and
  never a decision, so the budget is "at most one short id in twenty is blanked".
- S4 0 queries in N3 change.

Expectation written before the run: S1 passes narrowly (dev pooled 0.65; base62 is low because
lower-cased base62 has few digits), S2 and S4 pass, S3 passes narrowly (dev 4.5%). Ships ON is
expected but not safe.
"""

from __future__ import annotations

import random
import re
import string

MIN_LEN, MAX_LEN = 8, 11
MIN_RUNS = 4
SHORT_THRESHOLD = 5.0
TEST_SEED = 6060
N_PER_FAMILY = 300
MIN_RECALL = 0.60
MAX_OUTSIDE_FPR = 0.05
SHORT_FAMILIES = {
    "short_lower_alnum": string.ascii_lowercase + string.digits,
    "short_hex": "0123456789abcdef",
    "short_base62": string.ascii_letters + string.digits,
}
REPORT_ONLY_FAMILIES = {"short_symbols": string.ascii_letters + string.digits + "!#$%^&*~+="}
SHAPE_RE = re.compile(r"^(?=[a-z0-9]*\d)(?=[a-z0-9]*[a-z])[a-z0-9]{%d,%d}$" % (MIN_LEN, MAX_LEN))
EXCLUDE_RE = re.compile(r"^(?:0x[0-9a-f]+|\d+x\d+[a-z]*)$")


def letter_digit_runs(token: str) -> int:
    """Number of maximal letter / digit runs (``rtl8723be`` -> 3)."""
    if not token:
        return 0
    return 1 + sum(token[i].isdigit() != token[i - 1].isdigit() for i in range(1, len(token)))


def short_secrets(families: dict[str, str], n_per_family: int, seed: int) -> list[tuple[str, str]]:
    """Seeded synthetic short secrets, lower-cased, each with a letter and a digit (symbols kept)."""
    rng = random.Random(seed)
    out: list[tuple[str, str]] = []
    for fam, alphabet in families.items():
        got = 0
        while got < n_per_family:
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(MIN_LEN, MAX_LEN))).lower()
            if any(c.isalpha() for c in s) and any(c.isdigit() for c in s):
                out.append((fam, s))
                got += 1
    return out


def ships(result: dict) -> bool:
    """The frozen call: all four checks."""
    return all(result["checks"].values())
