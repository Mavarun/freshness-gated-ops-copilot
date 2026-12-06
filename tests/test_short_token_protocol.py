"""The Dec 6 short-token protocol is frozen: constants, set construction and the call."""

from ops_copilot import short_token_protocol as P


def test_frozen_constants():
    assert (P.MIN_LEN, P.MAX_LEN, P.MIN_RUNS, P.SHORT_THRESHOLD) == (8, 11, 4, 5.0)
    assert (P.TEST_SEED, P.N_PER_FAMILY, P.MIN_RECALL, P.MAX_OUTSIDE_FPR) == (6060, 300, 0.60, 0.05)
    assert set(P.SHORT_FAMILIES) == {"short_lower_alnum", "short_hex", "short_base62"}
    assert set(P.REPORT_ONLY_FAMILIES) == {"short_symbols"}


def test_runs_and_shape():
    assert P.letter_digit_runs("rtl8723be") == 3
    assert P.letter_digit_runs("q7xf2lpz9") == 6
    assert P.letter_digit_runs("") == 0
    assert P.SHAPE_RE.match("q7xf2lpz9") and not P.SHAPE_RE.match("postgres")
    assert not P.SHAPE_RE.match("12345678") and not P.SHAPE_RE.match("abc12345678x")
    assert P.EXCLUDE_RE.match("0x7fffffff") and P.EXCLUDE_RE.match("1920x1080") and P.EXCLUDE_RE.match("720x482px")
    assert not P.EXCLUDE_RE.match("q7xf2lpz9")


def test_secrets_seeded_and_well_formed():
    a = P.short_secrets(P.SHORT_FAMILIES, 50, P.TEST_SEED)
    assert a == P.short_secrets(P.SHORT_FAMILIES, 50, P.TEST_SEED)
    assert len(a) == 150
    for _, s in a:
        assert P.MIN_LEN <= len(s) <= P.MAX_LEN and s == s.lower()
        assert any(c.isdigit() for c in s) and any(c.isalpha() for c in s)


def test_call_needs_every_check():
    assert P.ships({"checks": {"S1": True, "S2": True, "S3": True, "S4": True}})
    assert not P.ships({"checks": {"S1": True, "S2": True, "S3": False, "S4": True}})
