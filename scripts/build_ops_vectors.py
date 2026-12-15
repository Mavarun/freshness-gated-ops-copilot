#!/usr/bin/env python3
"""Build data/opsvec/ops_neighbours.json.gz from extracted Stack Exchange dump ``Posts.xml`` files.

    # one-off: extract Posts.xml from the archive.org dumps (any 7z tool), e.g.
    #   <dump-dir>/serverfault.com/Posts.xml  and  <dump-dir>/unix.stackexchange.com/Posts.xml
    python scripts/build_ops_vectors.py --dump-dir /path/to/dumps --cache-dir /tmp/opsvec_cache
    python scripts/build_ops_vectors.py ... --window 2 --dim 300 --vectors-out /tmp/v.npz   # design runs

The tokenised cache (one sequence per line) and the vector file stay outside the repo; only the
corpus-word neighbour table is committed. Takes ~15 min on 8 cores.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import ops_vectors as O  # noqa: E402
from ops_copilot.corpus import Corpus  # noqa: E402
from ops_copilot.word_vectors import corpus_words, words_fingerprint  # noqa: E402

DUMP_DIRS = {"serverfault": "serverfault.com", "unix": "unix.stackexchange.com"}
CHUNK = 64 * 1024 * 1024


def _chunks(path: Path):
    size = path.stat().st_size
    start = 0
    while start < size:
        yield start, min(start + CHUNK, size)
        start += CHUNK


def _tokenise(args) -> tuple[str, Counter]:
    site, path, lo, hi, out = args
    counts: Counter = Counter()
    with open(path, "rb") as f, open(out, "w", encoding="utf-8") as w:
        f.seek(lo)
        if lo:
            f.readline()  # a line belongs to the chunk it starts in
        while f.tell() < hi or (lo == 0 and f.tell() == 0):
            line = f.readline()
            if not line:
                break
            for seq in O.dump_sequences(site, [line.decode("utf-8", "replace")]):
                counts.update(seq)
                w.write(" ".join(seq) + "\n")
    return out, counts


def tokenise(dump_dir: Path, cache: Path, procs: int) -> Counter:
    done = cache / "counts.json"
    if done.exists():
        return Counter(json.loads(done.read_text()))
    cache.mkdir(parents=True, exist_ok=True)
    jobs = []
    for site, sub in DUMP_DIRS.items():
        p = dump_dir / sub / "Posts.xml"
        for i, (lo, hi) in enumerate(_chunks(p)):
            jobs.append((site, str(p), lo, hi, str(cache / f"{site}_{i:04d}.txt")))
    total: Counter = Counter()
    with Pool(procs) as pool:
        for _, c in pool.imap_unordered(_tokenise, jobs):
            total.update(c)
    done.write_text(json.dumps(total))
    return total


def id_sequences(cache: Path, index: dict):
    for f in sorted(cache.glob("*_*.txt")):
        for line in f.open(encoding="utf-8"):
            yield np.array([index.get(t, -1) for t in line.split()], dtype=np.int64)


def raw_fingerprint(dump_dir: Path) -> dict:
    out = {}
    for site, sub in DUMP_DIRS.items():
        p = dump_dir / sub / "Posts.xml"
        h = hashlib.sha256()
        with open(p, "rb") as f:
            h.update(f.read(1 << 20))
        out[site] = {"bytes": p.stat().st_size, "sha256_first_mib": h.hexdigest()}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-dir", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--window", type=int, default=O.WINDOW)
    ap.add_argument("--dim", type=int, default=O.DIM)
    ap.add_argument("--rank", choices=O.RANKS, default=O.RANK)
    ap.add_argument("--procs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--vectors-out", type=Path, help="also save the unit vectors (design runs; never committed)")
    ap.add_argument("--vectors-in", type=Path, help="reuse vectors saved by --vectors-out (same cache and window)")
    ap.add_argument("--no-table", action="store_true")
    a = ap.parse_args()
    counts = tokenise(a.dump_dir, a.cache_dir, a.procs)
    vocab = O.vocabulary(counts)
    index = {w: i for i, w in enumerate(vocab)}
    if a.vectors_in:
        z = np.load(a.vectors_in)
        if list(z["words"]) != vocab or z["vectors"].shape[1] != a.dim:
            raise SystemExit("--vectors-in does not match this cache / dim")
        vec, nnz = z["vectors"], int(z["nnz_ppmi"])
    else:
        m = O.cooccurrence(id_sequences(a.cache_dir, index), len(vocab), window=a.window)
        vec, nnz = O.ppmi_svd(m, dim=a.dim)
    n_seq = sum(1 for f in a.cache_dir.glob("*_*.txt") for _ in f.open(encoding="utf-8"))
    meta = {"sites": list(DUMP_DIRS), "raw": raw_fingerprint(a.dump_dir), "n_sequences": n_seq,
            "n_tokens": int(sum(counts.values())), "vocab": len(vocab), "window": a.window,
            "min_count": O.MIN_COUNT, "vocab_size_cap": O.VOCAB_SIZE, "cds_alpha": O.CDS_ALPHA, "dim": a.dim,
            "eig_p": O.EIG_P, "svd_seed": O.SVD_SEED, "nnz_ppmi": nnz, "top_k": O.TOP_K, "floor": O.FLOOR}
    if a.vectors_out:
        np.savez_compressed(a.vectors_out, words=np.array(vocab), vectors=vec, nnz_ppmi=nnz)
    if a.no_table:
        print(json.dumps(meta, indent=1))
        return 0
    targets = corpus_words(f"{c.title} {c.text}" for c in Corpus().chunks)
    ov = O.OpsVectors(vocab, vec, meta)
    kw = {}
    if a.rank == "cos_cooc":
        tgt = sorted({t for t in targets if (t in ov.index or O.fold_token(t) in ov.index)})
        cols = np.array([ov.index.get(t, ov.index.get(O.fold_token(t), 0)) for t in tgt])
        co, df, n_docs = O.post_cooccurrence(id_sequences(a.cache_dir, index), len(vocab), cols)
        kw = {"cooc": co, "df": df, "n_docs": n_docs}
        meta["n_posts_cooc"] = n_docs
    meta.update({"rank": a.rank, "cand_k": O.CAND_K})
    rows = O.neighbour_rows(ov, targets, rank=a.rank, **kw)
    meta["corpus_words_fingerprint"] = words_fingerprint(targets)
    sha = O.dump_table(rows, meta)
    print(json.dumps(meta, indent=1), sha, len(rows), O.DEFAULT_TABLE.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
