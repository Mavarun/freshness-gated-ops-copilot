"""Ops-usage vectors: dump parsing, PPMI-SVD and the neighbour rows, on synthetic data."""

from collections import Counter

import numpy as np
import pytest

from ops_copilot import ops_vectors as ov
from ops_copilot.qa_translation import is_test


def _train_qid(site: str = "serverfault") -> int:
    return next(q for q in range(1, 1000) if not is_test(site, q))


def _test_qid(site: str = "serverfault") -> int:
    return next(q for q in range(1, 1000) if is_test(site, q))


def test_post_text_drops_code_tags_urls():
    t = ov.post_text("<p>restart the <b>daemon</b></p><pre>rm -rf /</pre> see https://x.org/a <code>ls</code>")
    assert "restart" in t and "daemon" in t and "rm" not in t and "x.org" not in t and "<" not in t and "ls" not in t


def test_parse_row_unescapes():
    row = ov.parse_row('  <row Id="7" PostTypeId="1" Title="Disk &amp; memory" Body="&lt;p&gt;hi&lt;/p&gt;" />')
    assert row["Id"] == "7" and row["Title"] == "Disk & memory" and row["Body"] == "<p>hi</p>"
    assert ov.parse_row("<posts>") is None


def test_row_sequences_skips_test_split_negative_answers_and_other_types():
    q = _train_qid()
    question = {"PostTypeId": "1", "Id": str(q), "Title": "Restart nginx servers", "Body": "<p>The server hangs</p>"}
    seqs = ov.row_sequences("serverfault", question)
    assert len(seqs) == 2 and "server" in seqs[0] and "hang" in seqs[1] or "hangs" in seqs[1]
    ans = {"PostTypeId": "2", "Id": "999999", "ParentId": str(q), "Score": "-1", "Body": "<p>reboot it</p>"}
    assert ov.row_sequences("serverfault", ans) == []
    assert ov.row_sequences("serverfault", dict(ans, Score="0")) != []
    assert ov.row_sequences("serverfault", dict(question, Id=str(_test_qid()))) == []
    assert ov.row_sequences("serverfault", dict(ans, Score="3", ParentId=str(_test_qid()))) == []
    assert ov.row_sequences("serverfault", {"PostTypeId": "5", "Id": str(q), "Body": "wiki"}) == []


def test_vocabulary_order_and_floor():
    c = Counter({"b": 5, "a": 5, "c": 9, "d": 1})
    assert ov.vocabulary(c, min_count=2, size=10) == ["c", "a", "b"]
    assert ov.vocabulary(c, min_count=2, size=2) == ["c", "a"]


def test_cooccurrence_symmetric_distance_weighted():
    m = ov.cooccurrence([np.array([0, 1, 2]), np.array([2, -1, 0])], 3, window=2).toarray()
    assert np.allclose(m, m.T)
    assert m[0, 1] == 1.0 and m[1, 2] == 1.0 and m[0, 2] == 0.5 + 0.5  # 0..2 at distance 2 twice
    assert m[1, 1] == 0


def _toy():
    rng = np.random.default_rng(0)
    # two interchangeable words (0, 1) share contexts 4-7; word 2 / 3 share contexts 8-11
    seqs = []
    for _ in range(3000):
        w = int(rng.integers(0, 4))
        ctx = int(rng.integers(4, 8) if w < 2 else rng.integers(8, 12))
        seqs.append(np.array([ctx, w, ctx]))
    return seqs


def test_ppmi_svd_unit_rows_deterministic_and_paradigmatic():
    seqs = _toy()
    m = ov.cooccurrence(seqs, 12, window=1)
    v1, nnz = ov.ppmi_svd(m, dim=4)
    v2, _ = ov.ppmi_svd(m, dim=4)
    assert np.allclose(np.linalg.norm(v1, axis=1), 1, atol=1e-5) and np.array_equal(v1, v2) and nnz > 0
    assert v1[0] @ v1[1] > 0.9 and v1[0] @ v1[2] < 0.5


def _vectors():
    words = ["lag", "latency", "latencies", "delay", "cpu", "x"]
    v = np.array([[1, 0, 0], [0.95, 0.31, 0], [0.95, 0.31, 0], [0.9, 0, 0.43], [0, 1, 0], [0, 0, 1]], dtype=np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return ov.OpsVectors(words, v, {})


def test_neighbour_rows_cos_excludes_self_and_fold_and_applies_floor():
    rows = ov.neighbour_rows(_vectors(), ["latencies", "delay", "lag", "cpu"], top_k=3, floor=0.5, rank="cos")
    assert [w for w, *_ in rows["lag"]] == ["latencies", "delay"]
    rows = ov.neighbour_rows(_vectors(), ["delays", "lag"], top_k=3, floor=0.5, rank="cos")
    assert all(w != "delays" for w, *_ in rows["delay"])  # its own plural is not a synonym
    assert "x" not in rows  # nothing clears the floor


def test_neighbour_rows_cooc_rerank_prefers_words_that_do_not_share_posts():
    vec = _vectors()
    targets = ["latencies", "delay"]
    df = np.array([100, 100, 100, 100, 100, 100], dtype=float)
    cooc = np.zeros((6, 2))
    cooc[0, 1] = 90  # columns follow the sorted targets: lag and latencies share posts (topical, demoted)
    cooc[0, 0] = 1
    rows = ov.neighbour_rows(vec, targets, top_k=2, floor=0.5, rank="cos_cooc", cooc=cooc, df=df, n_docs=1000)
    assert [w for w, *_ in rows["lag"]] == ["delay", "latencies"]
    w, cos, score = rows["lag"][0]
    assert cos == pytest.approx(0.9, abs=0.01) and score > cos
    with pytest.raises(ValueError):
        ov.neighbour_rows(vec, targets, rank="cos_cooc")
    with pytest.raises(ValueError):
        ov.neighbour_rows(vec, targets, rank="nope")


def test_dump_table_byte_stable_and_fold_lookup(tmp_path):
    rows = {"lag": [["latency", 0.9, 0.9]], "server": [["host", 0.6, 0.6]]}
    p = tmp_path / "t.json.gz"
    h1 = ov.dump_table(rows, {"k": 1}, p)
    b1 = p.read_bytes()
    assert ov.dump_table(rows, {"k": 1}, p) == h1 and p.read_bytes() == b1
    t = ov.load_table(str(p))
    assert t.get("LAG") == [("latency", 0.9, 0.9)] and t.get("servers") == [("host", 0.6, 0.6)] and t.get("zz") == []
