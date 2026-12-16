"""The ``wordnet_paraphrase_fold`` knob: off by default, and when on the pipeline sees the folded query."""

from __future__ import annotations

from dataclasses import replace

from ops_copilot.config import CopilotConfig
from ops_copilot.pipeline import Copilot


def test_knob_is_off_by_default_and_builds_nothing() -> None:
    assert CopilotConfig().wordnet_paraphrase_fold is False
    assert Copilot().wordnet_fold is None


def test_knob_on_folds_before_the_gates_and_keeps_known_queries() -> None:
    on = Copilot(config=replace(CopilotConfig(), wordnet_paraphrase_fold=True))
    off = Copilot()
    assert on.wordnet_fold is not None
    q = "What is the current checkout p99 latency?"
    assert on.wordnet_fold.apply(q).text == q
    assert on.ask(q).decision == off.ask(q).decision
    # a write verb the corpus knows is never rewritten, and the excluded verbs stay as typed
    assert on.wordnet_fold.apply("Please restart the checkout-api service now").mappings == ()
    assert on.wordnet_fold.apply("Can you reboot payments-worker?").mappings == ()


def test_fold_is_deterministic_across_instances() -> None:
    a = Copilot(config=replace(CopilotConfig(), wordnet_paraphrase_fold=True)).wordnet_fold
    b = Copilot(config=replace(CopilotConfig(), wordnet_paraphrase_fold=True)).wordnet_fold
    for q in ("Who commenced the freeze?", "When was the change begun?"):
        assert a.apply(q) == b.apply(q)


def test_default_matches_the_committed_verdict() -> None:
    import json
    from pathlib import Path

    art = json.loads((Path(__file__).resolve().parents[1] / "artifacts" / "wordnet_fold.json").read_text())
    assert CopilotConfig().wordnet_paraphrase_fold is art["result"]["ships"] is False
