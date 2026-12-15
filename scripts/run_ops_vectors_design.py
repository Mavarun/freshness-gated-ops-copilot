#!/usr/bin/env python3
"""Design grid for the ops-usage vectors on dev synonym pairs only -> artifacts/ops_vectors_design.{json,md}.

    python scripts/build_ops_vectors.py --dump-dir D --cache-dir C --window W --vectors-out V/wWd300.npz --no-table   # W = 1, 2, 5
    python scripts/run_ops_vectors_design.py --cache-dir C --vec-dir V

Cells: window {1, 2, 5} x rank {cos, cos_cooc} (dim 300 fixed). Selection rules are fixed in
``ops_vectors_design`` (most dev top-1 hits, then the hit / miss cosine gap, then the smaller window);
the floor rule picks the cosine floor for the chosen cell. No held-out pair is read.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_ops_vectors import id_sequences, tokenise  # noqa: E402
from ops_copilot import ops_vectors as O  # noqa: E402
from ops_copilot import ops_vectors_design as D  # noqa: E402
from ops_copilot.corpus import Corpus  # noqa: E402
from ops_copilot.word_vectors import corpus_words  # noqa: E402

WINDOWS = (1, 2, 5)
ART = ROOT / "artifacts"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--vec-dir", type=Path, required=True)
    a = ap.parse_args()
    counts = tokenise(Path("/nonexistent"), a.cache_dir, 1)  # cached counts only
    vocab = O.vocabulary(counts)
    index = {w: i for i, w in enumerate(vocab)}
    targets = corpus_words(f"{c.title} {c.text}" for c in Corpus().chunks)
    items = D.dev_items()
    readings, cells = {}, {}
    co = df = n_docs = None
    for w in WINDOWS:
        z = np.load(a.vec_dir / f"w{w}d300.npz")
        assert list(z["words"]) == vocab
        ov = O.OpsVectors(vocab, z["vectors"], {})
        if co is None:
            tgt = sorted({t for t in targets if (t in ov.index or O.fold_token(t) in ov.index)})
            cols = np.array([ov.index.get(t, ov.index.get(O.fold_token(t), 0)) for t in tgt])
            co, df, n_docs = O.post_cooccurrence(id_sequences(a.cache_dir, index), len(vocab), cols)
        for rank in O.RANKS:
            kw = {"cooc": co, "df": df, "n_docs": n_docs} if rank == "cos_cooc" else {}
            rows = O.neighbour_rows(ov, targets, rank=rank, **kw)
            table = O.NeighbourTable(rows, {})
            r = D.read(lambda t: [(x[0], x[1]) for x in table.get(t)], items)
            key = (w, O.RANKS.index(rank))
            readings[key] = r
            cells[key] = {"window": w, "rank": rank}
    chosen = D.choose_cell(readings)
    floor = D.choose_floor(readings[chosen])
    out = {"n_dev_items": len(items), "chosen": cells[chosen], "floor": floor,
           "floor_curve": D.floor_curve(readings[chosen]),
           "cells": [{**cells[k], **{kk: v for kk, v in r.items() if kk != "rows"}} for k, r in readings.items()],
           "chosen_rows": readings[chosen]["rows"]}
    (ART / "ops_vectors_design.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    md = ["# Ops-usage vectors: design grid on dev synonym pairs only", "",
          f"{len(items)} novel dev words of the dev pairs (no held-out pair is read). Hit = the top-1 corpus word "
          "is a content word of the key the replacement stood in for.", "",
          "| window | rank | covered | top-1 hits | key in top 3 | median cos, hits | median cos, misses |",
          "| ---: | :--- | ---: | ---: | ---: | ---: | ---: |"]
    for c in out["cells"]:
        hc = "-" if c["hit_cos_median"] is None else f"{c['hit_cos_median']:.3f}"
        mc = "-" if c["miss_cos_median"] is None else f"{c['miss_cos_median']:.3f}"
        md.append(f"| {c['window']} | `{c['rank']}` | {c['covered']} | {c['hits']} | {c['in_top3']} | {hc} | {mc} |")
    md += ["", f"Chosen cell: window {out['chosen']['window']}, `{out['chosen']['rank']}`. Floor rule -> {floor}.", "",
           "| floor | top-1 hits >= floor | top-1 misses >= floor |", "| ---: | ---: | ---: |"]
    md += [f"| {r['floor']:.2f} | {r['hits']} | {r['misses']} |" for r in out["floor_curve"]]
    md += ["", "Top-1 hits of the chosen cell: " + ", ".join(
        f"`{r['word']}` -> `{r['top1']}` ({r['cos']:.3f})" for r in out["chosen_rows"] if r["hit"]) + "."]
    (ART / "ops_vectors_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
