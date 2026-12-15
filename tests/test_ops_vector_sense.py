"""OpsVectorSense: floor, corpus restriction, scopes; knob wiring in the pipeline."""

import dataclasses

import pytest

from ops_copilot.config import CopilotConfig
from ops_copilot.ops_vectors import NeighbourTable, OpsVectorSense
from ops_copilot.pipeline import Copilot

TABLE = NeighbourTable(
    {
        "lag": [["latencies", 0.8, 0.5], ["delay", 0.7, 0.6], ["disk", 0.4, 0.4]],
        "restart": [["restarts", 0.9, 0.9], ["reboot", 0.66, 0.6]],
        "zzzq": [["delay", 0.9, 0.9]],
    },
    {"floor": 0.3},
)
CORPUS = frozenset({"latencies", "reboot", "restart", "disk", "lag"})


def _s(**kw):
    return OpsVectorSense(CORPUS, TABLE, **kw)


def test_floor_corpus_and_order():
    s = _s(min_cos=0.65, max_neighbours=3)
    assert s.candidates("lag") == [("latencies", 0.8)]  # delay is not a corpus word, disk is under the floor
    assert [n.word for n in s.neighbours("lag")] == ["latencies"]
    assert s.neighbours("lag")[0].source == "ops_vectors"
    assert s.candidates("restart") == [("reboot", 0.66)]  # its own plural never counts
    assert _s(min_cos=0.3, max_neighbours=3).candidates("lag") == [("latencies", 0.8), ("disk", 0.4)]


def test_scopes():
    table = NeighbourTable({"bounce": [["reboot", 0.9, 0.9]]}, {"floor": 0.3})
    known = OpsVectorSense(CORPUS, table, scope="known")
    assert known.neighbours("bounce") == ()
    every = OpsVectorSense(CORPUS, table, scope="all")
    assert [n.word for n in every.neighbours("bounce")] == ["reboot"]
    lone = OpsVectorSense(CORPUS, table, scope="lone")
    assert lone.lone_unknown and [n.word for n in lone.neighbours("bounce")] == ["reboot"]
    lone2 = OpsVectorSense(CORPUS, table, scope="lone")
    lone2.set_suspend_unknown(True)
    assert lone2.neighbours("bounce") == ()
    assert every.neighbours("ab") == () and every.neighbours("abc123") == ()


def test_validation():
    with pytest.raises(ValueError):
        _s(scope="some")
    with pytest.raises(ValueError):
        _s(min_cos=0.2)
    with pytest.raises(ValueError):
        _s(max_neighbours=0)


def test_knob_off_by_default_and_wired_when_on():
    assert CopilotConfig().use_ops_vectors is False
    assert Copilot().opsvec is None
    on = Copilot(config=dataclasses.replace(CopilotConfig(), use_ops_vectors=True, ops_vectors_scope="all"))
    assert isinstance(on.opsvec, OpsVectorSense) and on.opsvec.min_cos == 0.65
    assert on.noun_sense is not None
    with pytest.raises(ValueError):
        Copilot(config=dataclasses.replace(CopilotConfig(), use_ops_vectors=True, ops_vectors_scope="x"))
