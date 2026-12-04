"""text.light_stem (Dec 4): the frozen light suffix-stripping stem."""

from __future__ import annotations

import pytest

from ops_copilot.text import STEM_PREFIX, light_stem, stem_forms


@pytest.mark.parametrize("a, b", [("rotation", "rotate"), ("rotated", "rotating"), ("enabled", "enablement"),
                                  ("assigned", "assignee"), ("evicting", "evictions"), ("climbing", "climbed"),
                                  ("scaling", "scale"), ("reinstalled", "reinstall"), ("stopped", "stopping")])
def test_inflections_share_a_stem(a, b):
    assert light_stem(a) == light_stem(b) is not None


@pytest.mark.parametrize("tok", ["burn", "p99", "checkout-api", "inc-4821", "2410", "pool"])
def test_short_or_identifier_tokens_have_no_stem(tok):
    assert light_stem(tok) is None


def test_stem_floor_and_namespace():
    assert light_stem("signal") == STEM_PREFIX + "signal"  # "al" is not a suffix
    assert light_stem("running") == STEM_PREFIX + "runn"  # undoubling would leave 3 characters
    assert light_stem("saturation") != light_stem("saturated")  # longest-first "ation" (a known miss)
    assert all(s.startswith(STEM_PREFIX) for s in stem_forms(["rotation", "enabled", "p99"]))
    assert len(stem_forms(["rotation", "enabled", "p99"])) == 2
