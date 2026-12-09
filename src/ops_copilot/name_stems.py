"""Known-name stems for the Dec 9 cued rule (``short_cue_v3_protocol``): built once, committed, loaded here.

``build(raw_dir)`` follows the frozen recipe: leading letter runs (>= 3 letters) of Dec 6-shape tokens in the
Stack Exchange *train* split, plus the same stems of the spent Dec 7 / Dec 8 benign identifiers. The fresh
Dec 9 set and the Stack Exchange test split are never read. ``artifacts/name_stems.json`` is the result;
CI loads it (the raw pages are local only) and re-derives the spent-set part offline.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_token_protocol as P
from ops_copilot.short_cue_v3_protocol import leading_stem

ARTIFACT = Path(__file__).resolve().parents[2] / "artifacts" / "name_stems.json"


def _ident(sentence: str) -> str:
    return next(w for w in sentence.split() if P.SHAPE_RE.match(w))


def spent_stems() -> Counter:
    c: Counter = Counter()
    for s in C.BENIGN_CUED + V2.BENIGN_CUED_V2:
        st = leading_stem(_ident(s))
        if st:
            c[st] += 1
    return c


def train_stems(raw_dir: Path) -> tuple[Counter, int]:
    """Stems of Dec 6-shape tokens in the Stack Exchange train split (Dec 7's extraction, train side)."""
    from ops_copilot.qa_translation import clean_markdown, is_test
    from ops_copilot.secret_entropy import _RUN_RE, _strip_span
    from ops_copilot.short_token_eval import SE_ANSWER_CHARS

    c: Counter = Counter()
    n = 0
    for f in sorted(Path(raw_dir).glob("*.json.gz")):
        site = f.name.split("-")[0]
        for q in json.loads(gzip.decompress(f.read_bytes())).get("items", []):
            if is_test(site, int(q["question_id"])):
                continue
            texts = [q.get("title", "")] + [clean_markdown(a.get("body_markdown", ""))[:SE_ANSWER_CHARS]
                                           for a in (q.get("answers") or [])[:2]]
            for tx in texts:
                for m in _RUN_RE.finditer(tx):
                    a, b = _strip_span(tx, m.start(), m.end())
                    t = tx[a:b].lower()
                    if P.SHAPE_RE.match(t) and not P.EXCLUDE_RE.match(t):
                        n += 1
                        st = leading_stem(t)
                        if st:
                            c[st] += 1
    return c, n


def build(raw_dir: Path) -> dict[str, Any]:
    tr, n = train_stems(raw_dir)
    sp = spent_stems()
    return {"recipe": "leading [a-z] run >= 3 letters of Dec 6-shape tokens", "train_tokens": n,
            "train_stems": dict(sorted(tr.items())), "spent_stems": dict(sorted(sp.items())),
            "stems": sorted(set(tr) | set(sp))}


@lru_cache(maxsize=None)
def _load() -> dict[str, Any]:
    return json.loads(ARTIFACT.read_text())


def name_stems(include_spent: bool = True) -> frozenset[str]:
    a = _load()
    return frozenset(a["stems"]) if include_spent else frozenset(a["train_stems"])
