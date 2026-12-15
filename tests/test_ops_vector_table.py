"""The committed ops-usage neighbour table: provenance, shape, size and corpus restriction."""

import gzip
import hashlib
import json

from ops_copilot import ops_vectors as O
from ops_copilot.corpus import Corpus
from ops_copilot.word_vectors import corpus_words, words_fingerprint

RAW = gzip.decompress(O.DEFAULT_TABLE.read_bytes())
TABLE = json.loads(RAW)
META = TABLE["meta"]


def test_size_and_hash():
    assert O.DEFAULT_TABLE.stat().st_size < 512 * 1024
    assert hashlib.sha256(RAW).hexdigest() == "7a64550d0151fd5d6b6a6949a4b9832d9619629460cd768483324b6fdc9d3a4a"


def test_meta_matches_the_fixed_method_and_design_cell():
    assert META["sites"] == list(O.SITES) and META["window"] == O.WINDOW == 1 and META["rank"] == O.RANK == "cos_cooc"
    assert (META["dim"], META["min_count"], META["cds_alpha"], META["eig_p"], META["svd_seed"]) == (
        O.DIM, O.MIN_COUNT, O.CDS_ALPHA, O.EIG_P, O.SVD_SEED)
    assert (META["top_k"], META["floor"], META["cand_k"]) == (O.TOP_K, O.FLOOR, O.CAND_K)
    assert META["n_tokens"] == 63_661_527 and META["vocab"] == 18_053 and META["nnz_ppmi"] == 7_919_822
    assert set(META["raw"]) == {"serverfault", "unix"}


def test_rows_are_corpus_words_sorted_and_above_floor():
    targets = corpus_words(f"{c.title} {c.text}" for c in Corpus().chunks)
    assert META["corpus_words_fingerprint"] == words_fingerprint(targets)
    allowed = set(targets)
    rows = TABLE["neighbours"]
    assert len(rows) == 9802
    for w, got in rows.items():
        assert 1 <= len(got) <= O.TOP_K
        scores = [s for _, _, s in got]
        assert scores == sorted(scores, reverse=True)
        for t, cos, _ in got:
            assert t in allowed and t != w and cos >= O.FLOOR


def test_loader():
    t = O.load_table()
    assert t.meta["rank"] == "cos_cooc" and t.get("nonexistentword") == []
