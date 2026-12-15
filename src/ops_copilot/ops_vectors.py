"""Ops-usage word vectors from full Stack Exchange data dumps: a learned ops synonym model.

Every synonym resource tried so far either knows general English (counter-fitted vectors,
Datamuse, WordNet, Wiktionary) or was learned from too little ops text: the Oct 10
domain vectors (``domain_vectors.py``) saw about 12 MB of API pages, 6,000 words and 48
dimensions, and the Nov 11 weakness reads "an ops synonym model needs ops text with
paraphrase signal ... the Stack Exchange snapshot is too small". Ops words such as
``bounce`` or ``lag`` take their ops sense only in ops prose, so a general dictionary
cannot hold it, and a hand-written map may not (the held-out split forbids it).

This module learns word similarity from how practitioners use words, at a scale three
orders of magnitude larger: every question and answer of the public Server Fault and
Unix & Linux data dumps (``Posts.xml``, archive.org ``stackexchange`` collection). Two
words that fill the same slots ("___ the server after the update", "high ___ on the
link") get similar vectors whether or not a dictionary pairs them.

Method (fixed a priori, Levy, Goldberg & Dagan 2015): symmetric window of ``WINDOW``
words weighted 1/distance; vocabulary = the ``VOCAB_SIZE`` most frequent words with
count >= ``MIN_COUNT``; positive PMI with context-distribution smoothing 0.75; truncated
SVD (``sklearn`` randomized, ``random_state=0``) to ``DIM`` dimensions with eigenvalue
weighting 0.5; unit rows; ``DIM`` = 300. A narrow window is the textbook choice for
*substitutable* (paradigmatic) rather than topical similarity.

Rerank (optional): synonyms are used *instead of* each other, so they rarely sit in the same
post, while topical neighbours (``throughput`` / ``latency``) do. ``cos_cooc`` keeps the
``CAND_K`` nearest corpus words by cosine and orders them by ``cos / sqrt(r)``, where ``r`` =
(posts with both + 1) / (expected posts with both + 1) under independence.

The window (1 / 2 / 5) and the rank (``cos`` / ``cos_cooc``) were chosen on dev synonym pairs
only (``ops_vectors_design.py``, ``artifacts/ops_vectors_design.md``); no held-out pair was read.

Tokens: ``qa_translation.words`` (plain alphabetic content words, plural-folded) of the
title and the HTML body with ``<pre>`` / ``<code>`` blocks, tags and entities removed.
Questions in the QA-translation test split (``qa_translation.is_test``) and their
answers are skipped, so nothing evaluated on that split is trained on. Nothing is
filtered by eval, held-out or corpus words.

Committed form (``data/opsvec/ops_neighbours.json.gz``): no vectors and no post text,
only, for every vocabulary word, its ``TOP_K`` nearest *corpus* content words (the only
words a grounding substitute may be) with cosine >= ``FLOOR`` as ``[word, cos, score]`` (score = the rank key). The grounder only ever maps a query word onto a corpus word,
so this is all it needs (same shape as ``word_vectors.cf_neighbours``).
"""

from __future__ import annotations

import gzip
import hashlib
import html
import io
import json
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Iterator, Sequence

import numpy as np

from ops_copilot.qa_translation import is_test, words
from ops_copilot.text import fold_token

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "opsvec"
DEFAULT_TABLE = DATA_DIR / "ops_neighbours.json.gz"
SITES = ("serverfault", "unix")
WINDOW = 1
MIN_COUNT = 50
VOCAB_SIZE = 40_000
CDS_ALPHA = 0.75
DIM = 300
EIG_P = 0.5
SVD_SEED = 0
TOP_K = 3
CAND_K = 10
FLOOR = 0.30
RANKS = ("cos", "cos_cooc")
RANK = "cos_cooc"
MAX_POST_TOKENS = 600

_ROW = re.compile(r"<row ([^>]*)/>")
_ATTR = re.compile(r'(\w+)="([^"]*)"')
_PRE = re.compile(r"<pre[^>]*>.*?</pre>|<code>.*?</code>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_URL = re.compile(r"https?://\S+|www\.\S+")


def post_text(body_html: str) -> str:
    """Prose of a dump ``Body`` (already attribute-unescaped): code, tags and URLs removed."""
    t = _PRE.sub(" ", body_html or "")
    t = _TAG.sub(" ", t)
    t = html.unescape(t)
    return _URL.sub(" ", t)


def parse_row(line: str) -> dict | None:
    """Attributes of one ``<row .../>`` line of a dump ``Posts.xml`` (None for other lines)."""
    m = _ROW.search(line)
    if not m:
        return None
    return {k: html.unescape(v) for k, v in _ATTR.findall(m.group(1))}


def row_sequences(site: str, row: dict) -> list[list[str]]:
    """Token sequences of one post (title, body); ``[]`` for skipped posts.

    Questions (type 1) and answers (type 2) only; a post whose question is in the
    QA-translation test split is skipped; answers need score >= 0.
    """
    kind = row.get("PostTypeId")
    if kind == "1":
        qid = int(row["Id"])
    elif kind == "2":
        qid = int(row.get("ParentId", 0) or 0)
        if int(row.get("Score", 0) or 0) < 0:
            return []
    else:
        return []
    if not qid or is_test(site, qid):
        return []
    out = []
    if kind == "1":
        out.append(words(row.get("Title", "")))
    out.append(words(post_text(row.get("Body", "")))[:MAX_POST_TOKENS])
    return [s for s in out if s]


def dump_sequences(site: str, lines: Iterable[str]) -> Iterator[list[str]]:
    for line in lines:
        row = parse_row(line)
        if row is not None:
            yield from row_sequences(site, row)


@dataclass
class OpsVectors:
    words: list[str]
    vectors: np.ndarray  # (n, dim) float32, unit rows
    meta: dict

    def __post_init__(self) -> None:
        self.index = {w: i for i, w in enumerate(self.words)}

    def vector(self, word: str) -> np.ndarray | None:
        i = self.index.get(word)
        return None if i is None else self.vectors[i]

    def similarity(self, a: str, b: str) -> float | None:
        va, vb = self.vector(a), self.vector(b)
        return None if va is None or vb is None else float(va @ vb)


def vocabulary(counts: Counter, min_count: int = MIN_COUNT, size: int = VOCAB_SIZE) -> list[str]:
    ranked = sorted(((w, c) for w, c in counts.items() if c >= min_count), key=lambda x: (-x[1], x[0]))
    return [w for w, _ in ranked[:size]]


def cooccurrence(id_seqs: Iterable[np.ndarray], n: int, window: int = WINDOW):
    """Symmetric 1/distance-weighted co-occurrence counts (csr, n x n); ids < 0 are dropped."""
    from scipy.sparse import coo_matrix

    total = None
    buf_r, buf_c, buf_v, size = [], [], [], 0

    def flush(total):
        r, c, v = np.concatenate(buf_r), np.concatenate(buf_c), np.concatenate(buf_v)
        m = coo_matrix((v, (r, c)), shape=(n, n)).tocsr()
        return m if total is None else total + m

    for ids in id_seqs:
        for d in range(1, window + 1):
            if len(ids) <= d:
                break
            a, b = ids[:-d], ids[d:]
            keep = (a >= 0) & (b >= 0)
            k = int(keep.sum())
            if k:
                buf_r += [a[keep], b[keep]]
                buf_c += [b[keep], a[keep]]
                w = np.full(k, 1.0 / d, dtype=np.float64)
                buf_v += [w, w]
                size += 2 * k
        if size > 20_000_000:
            total = flush(total)
            buf_r, buf_c, buf_v, size = [], [], [], 0
    if buf_r:
        total = flush(total)
    return total


def ppmi_svd(m, dim: int = DIM, cds_alpha: float = CDS_ALPHA, eig_p: float = EIG_P, seed: int = SVD_SEED):
    """Unit-row PPMI + truncated-SVD vectors of a symmetric co-occurrence matrix."""
    from scipy.sparse import csr_matrix
    from sklearn.decomposition import TruncatedSVD

    n = m.shape[0]
    total = m.sum()
    row_sum = np.asarray(m.sum(axis=1)).ravel()
    ctx = np.asarray(m.sum(axis=0)).ravel() ** cds_alpha
    ctx = ctx / ctx.sum()
    coo = m.tocoo()
    pmi = np.log((coo.data / total) / ((row_sum[coo.row] / total) * ctx[coo.col]))
    keep = pmi > 0
    ppmi = csr_matrix((pmi[keep], (coo.row[keep], coo.col[keep])), shape=(n, n))
    svd = TruncatedSVD(n_components=dim, algorithm="randomized", n_iter=7, random_state=seed)
    u = svd.fit_transform(ppmi)
    s = svd.singular_values_
    vec = u / s * (s**eig_p)
    signs = np.sign(vec[np.argmax(np.abs(vec), axis=0), np.arange(dim)])
    vec = vec * signs
    vec = vec / np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), 1e-12)
    return vec.astype(np.float32), int(ppmi.nnz)


def neighbour_rows(ov: OpsVectors, targets: Sequence[str], top_k: int = TOP_K, floor: float = FLOOR,
                   rank: str = RANK, cooc=None, df=None, n_docs: int | None = None, cand_k: int = CAND_K) -> dict:
    """For every vocabulary word: up to ``top_k`` corpus target words as ``[word, cos, score]``.

    Candidates are the ``cand_k`` nearest targets with cosine >= ``floor`` (self and plural fold
    excluded). ``rank="cos"`` keeps cosine order (score = cos); ``rank="cos_cooc"`` orders them by
    ``cos / sqrt(r)`` with ``r`` the post co-occurrence ratio, which needs ``cooc`` (vocab x
    target-column counts of posts holding both, any ``[i, j]``-indexable), ``df`` (posts per
    vocabulary word) and ``n_docs``. A target matches a vocabulary word directly or by plural fold.
    """
    if rank not in RANKS:
        raise ValueError(f"rank must be one of {RANKS}")
    if rank == "cos_cooc" and (cooc is None or df is None or not n_docs):
        raise ValueError("cos_cooc needs cooc, df and n_docs")
    tgt = sorted({t for t in targets if (t in ov.index or fold_token(t) in ov.index)})
    tcol = np.array([ov.index.get(t, ov.index.get(fold_token(t), 0)) for t in tgt])
    tvec = ov.vectors[tcol]
    out: dict[str, list] = {}
    for start in range(0, len(ov.words), 4096):
        sims = ov.vectors[start : start + 4096] @ tvec.T
        for i, row in enumerate(sims):
            wi = start + i
            w = ov.words[wi]
            order = np.argsort(-row, kind="stable")
            cand = []
            for j in order[: cand_k + 3]:
                t = tgt[j]
                if t == w or fold_token(t) == w or fold_token(t) == fold_token(w):
                    continue
                if row[j] < floor:
                    break
                cand.append((t, float(row[j]), j))
                if len(cand) >= cand_k:
                    break
            if not cand:
                continue
            if rank == "cos":
                got = [[t, round(c, 3), round(c, 3)] for t, c, _ in cand]
            else:
                got = []
                for t, c, j in cand:
                    exp = float(df[wi]) * float(df[tcol[j]]) / float(n_docs)
                    r = (float(cooc[wi, j]) + 1.0) / (exp + 1.0)
                    got.append([t, round(c, 3), round(c / np.sqrt(r), 3)])
                got.sort(key=lambda x: (-x[2], x[0]))
            out[w] = got[:top_k]
    return out


def post_cooccurrence(id_seqs: Iterable[np.ndarray], n: int, cols: np.ndarray):
    """(vocab x len(cols)) counts of posts holding both words, posts per word, and the post count."""
    from scipy.sparse import csr_matrix

    rows, ids_all, n_docs = [], [], 0
    for ids in id_seqs:
        u = np.unique(ids[ids >= 0])
        if u.size:
            rows.append(np.full(u.size, n_docs, dtype=np.int64))
            ids_all.append(u)
            n_docs += 1
    r, c = np.concatenate(rows), np.concatenate(ids_all)
    x = csr_matrix((np.ones(r.size, dtype=np.float32), (r, c)), shape=(n_docs, n))
    df = np.asarray(x.sum(axis=0)).ravel()
    co = (x.T @ x[:, cols]).toarray()
    return co, df, n_docs


def dump_table(rows: dict, meta: dict, path: Path = DEFAULT_TABLE) -> str:
    """Byte-stable gzip JSON (zero mtime); returns the payload SHA-256."""
    payload = json.dumps({"meta": meta, "neighbours": rows}, sort_keys=True, separators=(",", ":")).encode()
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as gz:
        gz.write(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buf.getvalue())
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class NeighbourTable:
    neighbours: dict
    meta: dict

    def get(self, word: str) -> list:
        w = word.lower()
        return self.neighbours.get(w) or self.neighbours.get(fold_token(w)) or []


@lru_cache(maxsize=2)
def load_table(path: str | None = None) -> NeighbourTable:
    raw = json.loads(gzip.decompress(Path(path or DEFAULT_TABLE).read_bytes()))
    return NeighbourTable({k: [tuple(x) for x in v] for k, v in raw["neighbours"].items()}, raw["meta"])


SCOPES = ("known", "lone", "all")
MIN_WORD_LEN = 3


@dataclass
class OpsVectorSense:
    """Corpus words whose ops-usage vectors are nearest to a query word (noun read-path backoff).

    A candidate is a table neighbour with cosine >= ``min_cos`` that is a corpus word (directly or
    by plural fold) and is not the query word itself, in table order (the ``cos_cooc`` rank).
    Scopes as in ``DupeParaphraseSense``: ``known`` expands corpus words only, ``lone`` also maps
    an unknown word when it is the query's only unknown content word, ``all`` maps every unknown
    word. No candidate means the word stays a high-weight unknown and grounding refuses as before.
    """

    corpus_words: frozenset
    table: NeighbourTable
    min_cos: float = 0.65
    scope: str = "known"
    max_neighbours: int = 1
    suspend_unknown: bool = False

    term_kind = "ops_vectors"

    def __post_init__(self) -> None:
        if self.scope not in SCOPES:
            raise ValueError(f"scope must be one of {SCOPES}, got {self.scope!r}")
        if self.min_cos < float(self.table.meta.get("floor", FLOOR)):
            raise ValueError("min_cos must be >= the table's build floor")
        if self.max_neighbours < 1:
            raise ValueError("max_neighbours must be >= 1")
        self._cache: dict = {}

    @classmethod
    def from_corpus(cls, corpus_texts: list[str], table: NeighbourTable | None = None, **kw) -> "OpsVectorSense":
        from ops_copilot.word_vectors import corpus_words

        return cls(frozenset(corpus_words(corpus_texts)), table or load_table(), **kw)

    @property
    def lone_unknown(self) -> bool:
        return self.scope == "lone"

    def set_suspend_unknown(self, value: bool) -> None:
        self.suspend_unknown = bool(value)

    @staticmethod
    def lookupable(token: str) -> bool:
        from ops_copilot.text import is_identifier

        return token.isalpha() and not is_identifier(token) and len(token) >= MIN_WORD_LEN

    def _in_corpus(self, w: str) -> str | None:
        if w in self.corpus_words:
            return w
        for v in (w + "s", w + "es"):
            if v in self.corpus_words and fold_token(v) == w:
                return v
        return None

    def candidates(self, token: str) -> list[tuple[str, float]]:
        tok = token.lower()
        same = {tok, fold_token(tok)}
        out = []
        for other, cos, _score in self.table.get(tok):
            if cos < self.min_cos or other in same or fold_token(other) in same:
                continue
            word = self._in_corpus(other)
            if word is not None and word not in same and word not in {w for w, _ in out}:
                out.append((word, float(cos)))
        return out

    def neighbours(self, token: str) -> tuple:
        from ops_copilot.semantic import Neighbour

        if not self.lookupable(token):
            return ()
        tok = token.lower()
        known = tok in self.corpus_words or fold_token(tok) in self.corpus_words
        if not known and (self.scope == "known" or self.suspend_unknown):
            return ()
        if tok not in self._cache:
            self._cache[tok] = tuple(
                Neighbour(w, c, "ops_vectors") for w, c in self.candidates(tok)[: self.max_neighbours]
            )
        return self._cache[tok]
