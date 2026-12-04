"""grounding_stem (Dec 4, default off): light stems on both sides of the key-term check."""

from __future__ import annotations

from dataclasses import replace

from ops_copilot.config import CopilotConfig
from ops_copilot.grounding import Grounder


def test_default_is_off_and_pipeline_passes_it():
    from ops_copilot.pipeline import Copilot

    assert CopilotConfig().grounding_stem is False
    assert Copilot(config=CopilotConfig()).grounder.stem is False
    assert Copilot(config=replace(CopilotConfig(), grounding_stem=True)).grounder.stem is True


def test_stem_adds_support_and_never_removes_it():
    corpus = ["Rotate staging deploy credentials via the break-glass vault path.", "Unrelated page about Redis pools."]
    ev = corpus[0]
    q = "Who is rotating staging deploy credentials?"
    plain, stem = Grounder(corpus), Grounder(corpus, stem=True)
    assert "rotating" in plain.missing_terms(q, ev)
    assert "rotating" not in stem.missing_terms(q, ev)
    for query in (q, "Rotate staging credentials", "Which vault path holds staging credentials?"):
        assert set(stem.missing_terms(query, ev)) <= set(plain.missing_terms(query, ev))


def test_identifiers_stay_exact_under_stem():
    corpus = ["INC-4821 is open on checkout-api.", "INC-4822 is closed."]
    g = Grounder(corpus, stem=True)
    assert "inc-4821" in g.missing_terms("Is inc-4821 open?", corpus[1])


def test_default_follows_the_dec04_verdict():
    import json
    from pathlib import Path

    art = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "stem_grounding.json").read_text())
    assert art["result"]["ships"] is False
    assert CopilotConfig().grounding_stem is art["result"]["ships"]
