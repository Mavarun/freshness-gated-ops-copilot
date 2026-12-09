"""The committed name-stem vocabulary follows the Dec 9 frozen recipe (spent part re-derived offline)."""

import inspect
import json

from ops_copilot import name_stems as N
from ops_copilot.short_cue_v3_protocol import leading_stem

A = json.loads(N.ARTIFACT.read_text())


def test_spent_part_reproduces():
    assert A["spent_stems"] == dict(sorted(N.spent_stems().items()))


def test_union_and_counts():
    assert A["stems"] == sorted(set(A["train_stems"]) | set(A["spent_stems"]))
    assert (A["train_tokens"], len(A["train_stems"]), len(A["spent_stems"]), len(A["stems"])) == (869, 259, 67, 312)
    assert all(len(s) >= 3 and s.isalpha() and leading_stem(s + "1") == s for s in A["stems"])
    for st in ("secp", "llama", "gpt", "pbkdf", "asa"):  # Dec 8's six flags are covered by the spent part
        assert st in A["spent_stems"]


def test_builder_never_reads_the_fresh_set_or_test_split():
    src = inspect.getsource(N)
    assert "BENIGN_CUED_V3" not in src
    assert "if is_test(site, int(q[\"question_id\"])):\n                continue" in src


def test_loader():
    assert N.name_stems() == frozenset(A["stems"])
    assert N.name_stems(include_spent=False) == frozenset(A["train_stems"])
