#!/usr/bin/env python3
"""Build data/wordnet/wn_synset_fold.json.gz (Dec 16 WordNet paraphrase fold) from Princeton WordNet 3.0.

    python scripts/build_wordnet_fold.py --source /path/to/nltk_data/corpora/wordnet.zip

The archive's SHA-256 must equal ``wordnet_senses.SOURCE_SHA256``. Targets are the corpus words
(``word_vectors.corpus_words``); every part of speech is read and only mutual first-sense pairs are kept.
No eval file and no synonym-split word list is read.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot.corpus import Corpus  # noqa: E402
from ops_copilot.word_vectors import corpus_words, words_fingerprint  # noqa: E402
from ops_copilot.wordnet_fold import (  # noqa: E402
    DEFAULT_TABLE, POS_FILES, build_table, dump_table, parse_data, parse_exceptions, parse_index,
)
from ops_copilot.wordnet_fold_protocol import EXCLUDED, MAX_SENSE_RANK  # noqa: E402
from ops_copilot.wordnet_senses import SOURCE_LICENSE, SOURCE_NAME, SOURCE_SHA256, SOURCE_URL  # noqa: E402


def _lines(zf: zipfile.ZipFile, name: str):
    with zf.open(f"wordnet/{name}") as fh:
        yield from io.TextIOWrapper(fh, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", default=str(DEFAULT_TABLE))
    args = ap.parse_args(argv)
    src = Path(args.source)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        raise SystemExit(f"unexpected source sha256 {digest} (want {SOURCE_SHA256})")
    with zipfile.ZipFile(src) as zf:
        data = {p: parse_data(_lines(zf, f"data.{n}")) for p, n in POS_FILES.items()}
        index = {p: parse_index(_lines(zf, f"index.{n}")) for p, n in POS_FILES.items()}
        exc = {p: parse_exceptions(_lines(zf, f"{n}.exc")) for p, n in POS_FILES.items()}
    targets = corpus_words(f"{c.title} {c.text}" for c in Corpus().chunks)
    table = build_table(data, index, exc, targets)
    n_multi = sum(" " in k for k in table["fold"])
    meta = {
        "source": SOURCE_NAME, "source_url": SOURCE_URL, "source_sha256": digest,
        "source_license": SOURCE_LICENSE, "protocol": "wordnet_fold_protocol (2026-12-16)",
        "max_sense_rank": MAX_SENSE_RANK, "excluded": sorted(EXCLUDED),
        "n_corpus_words": len(targets), "corpus_fingerprint": words_fingerprint(targets),
        "n_keys": len(table["fold"]), "n_multiword_keys": n_multi,
        "n_targets_reached": len({t for v in table["fold"].values() for t, _ in v}),
        "n_exceptions": len(table["exceptions"]),
    }
    out = Path(args.out)
    dump_table(table, meta, out)
    print({k: v for k, v in meta.items() if k.startswith("n_")}, f"-> {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
