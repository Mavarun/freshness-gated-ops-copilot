"""One run of the Dec 7 cued short-token protocol (``short_cue_protocol``); decides ``CUED_SHORT_TOKEN``.

C1 / C3 / C4 and the report-only P2 and pipeline reading are offline and re-computed in CI. C2 needs
the pinned Stack Exchange raw pages (local only, like the Dec 6 S3); its counts are read from the
committed artifact.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN, _RUN_RE, _strip_span
from ops_copilot.secret_entropy_eval import NEGATIVE_FILES, _texts
from ops_copilot.short_token_eval import QUERY_FILES, SE_ANSWER_CHARS


def _patterns():
    from ops_copilot.explain_redact import CUED_PATTERNS, SENSITIVE_PATTERNS

    return SENSITIVE_PATTERNS, CUED_PATTERNS


def redacted(text: str, patterns) -> str:
    """Both redaction passes on one string, with the string itself as context."""
    from ops_copilot.explain_redact import _fragment_re, _redact_str

    return _redact_str(text, _fragment_re((text,), patterns), patterns)[0]


def _secrets() -> list[tuple[str, str]]:
    return P.short_secrets(P.SHORT_FAMILIES, C.N_PER_FAMILY, C.TEST_SEED)


def pasted(templates, label: str) -> dict[str, Any]:
    """Secrets pasted into ``templates``: rows whose redacted sentence still holds the secret."""
    shipped, cued = _patterns()
    fam: dict[str, dict[str, int]] = {}
    tpl: dict[str, dict[str, int]] = {}
    missed: list[str] = []
    for f, s in _secrets():
        for t in templates:
            q = t.format(s=s).lower()
            a, b = s not in redacted(q, shipped), s not in redacted(q, cued)
            for d, k in ((fam, f), (tpl, t)):
                r = d.setdefault(k, {"n": 0, "caught_shipped": 0, "caught_cued": 0})
                r["n"] += 1
                r["caught_shipped"] += a
                r["caught_cued"] += b
            if not b and len(missed) < 8:
                missed.append(q)
    n = sum(r["n"] for r in fam.values())
    return {"set": label, "n": n, "by_family": fam, "by_template": tpl, "missed_examples": missed,
            "rate_shipped": round(sum(r["caught_shipped"] for r in fam.values()) / n, 4),
            "rate_cued": round(sum(r["caught_cued"] for r in fam.values()) / n, 4)}


def benign() -> dict[str, Any]:
    shipped, cued = _patterns()
    changed = [s for s in C.BENIGN_CUED if redacted(s, cued) != redacted(s, shipped)]
    return {"n": len(C.BENIGN_CUED), "changed": changed}


def over_redaction() -> dict[str, Any]:
    from ops_copilot.explain_redact import find_sensitive

    shipped, cued = _patterns()
    out = {}
    for label, path in {**QUERY_FILES, **NEGATIVE_FILES}.items():
        xs = list(_texts(path))
        ch = [x for x in xs if find_sensitive(x.lower(), patterns=cued) != find_sensitive(x.lower(), patterns=shipped)]
        out[label] = {"n": len(xs), "changed": ch}
    return out


def outside(raw_dir: Path, split: str = "test") -> dict[str, Any]:
    """Dec 6 extraction of letter+digit 8-11 character tokens, now judged with the 3 tokens before them."""
    from ops_copilot.qa_translation import clean_markdown, is_test

    n = n_cued = 0
    flagged: list[str] = []
    cued_tokens: list[str] = []
    for f in sorted(raw_dir.glob("*.json.gz")):
        site = f.name.split("-")[0]
        for q in json.loads(gzip.decompress(f.read_bytes())).get("items", []):
            if (split == "test") != is_test(site, int(q["question_id"])):
                continue
            texts = [q.get("title", "")] + [clean_markdown(a.get("body_markdown", ""))[:SE_ANSWER_CHARS]
                                           for a in (q.get("answers") or [])[:2]]
            for tx in texts:
                words: list[str] = []
                for m in _RUN_RE.finditer(tx):
                    a, b = _strip_span(tx, m.start(), m.end())
                    t = tx[a:b].lower()
                    if P.SHAPE_RE.match(t):
                        n += 1
                        if CUED_SHORT_RANDOM_TOKEN.cued(words):
                            n_cued += 1
                            cued_tokens.append(t)
                            if CUED_SHORT_RANDOM_TOKEN.is_random(t):
                                flagged.append(t)
                    words.append(t)
    return {"split": split, "n_tokens": n, "n_cued": n_cued, "cued_distinct": sorted(Counter(cued_tokens)),
            "n_flagged": len(flagged), "rate": round(len(flagged) / max(n, 1), 4),
            "flagged_distinct": sorted(Counter(flagged))}


def decide(p1: dict, out: dict, ben: dict, over: dict) -> dict[str, Any]:
    checks = {
        "C1": p1["rate_cued"] >= C.MIN_CUED_RECALL,
        "C2": out["rate"] <= C.MAX_OUTSIDE_FPR,
        "C3": len(ben["changed"]) <= C.MAX_BENIGN_FLAGS,
        "C4": sum(len(r["changed"]) for r in over.values()) == 0,
    }
    res = {"checks": checks}
    res["ships"] = C.ships(res)
    return res


def offline() -> dict[str, Any]:
    from ops_copilot.explain_eval import RANDOM_TOKEN_TEMPLATES

    return {"cued": pasted(C.CUED_TEMPLATES, "P1 cued"), "uncued": pasted(RANDOM_TOKEN_TEMPLATES, "P2 uncued"),
            "benign": benign(), "over_redaction": over_redaction()}


def run(raw_dir: Path) -> dict[str, Any]:
    a = offline()
    a["outside"] = outside(raw_dir)
    a["result"] = decide(a["cued"], a["outside"], a["benign"], a["over_redaction"])
    return a
