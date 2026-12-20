"""Per-row answerability oracle (Dec 20): apply the frozen human substitutions of
``answerability_oracle_protocol`` to a held-out query. Diagnostic only; no product module imports this."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ops_copilot.answerability_oracle_protocol import ORACLE_SUBSTITUTIONS


@dataclass(frozen=True)
class Substitution:
    span: str
    term: str
    start: int
    end: int


def find_span(query: str, span: str) -> tuple[int, int]:
    """Offsets of ``span`` in ``query`` as a whole token span (case-insensitive); exactly one match required."""
    hits = list(re.finditer(rf"(?<![\w-]){re.escape(span)}(?![\w-])", query, re.I))
    if len(hits) != 1:
        raise ValueError(f"{span!r} matches {len(hits)} times in {query!r}")
    return hits[0].start(), hits[0].end()


def substitutions(row_id: str, query: str) -> list[Substitution]:
    out = []
    for span, term in ORACLE_SUBSTITUTIONS[row_id]:
        s, e = find_span(query, span)
        out.append(Substitution(query[s:e], term, s, e))
    spans = sorted((x.start, x.end) for x in out)
    for (_s1, e1), (s2, _e2) in zip(spans, spans[1:]):
        if e1 > s2:
            raise ValueError(f"overlapping substitutions in {row_id}")
    return out


def apply(query: str, subs: list[Substitution]) -> str:
    """Replace the given spans, right to left so offsets stay valid."""
    for x in sorted(subs, key=lambda x: x.start, reverse=True):
        query = query[: x.start] + x.term + query[x.end :]
    return query


def oracle_query(row_id: str, query: str) -> str:
    return apply(query, substitutions(row_id, query))


def single_queries(row_id: str, query: str) -> list[tuple[str, str]]:
    """Report-only: (substitution label, query with only that substitution applied)."""
    return [(f"{x.span} -> {x.term}", apply(query, [x])) for x in substitutions(row_id, query)]
