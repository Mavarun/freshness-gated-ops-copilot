"""One run of the Dec 8 pre-registered tightened cue rule (``short_cue_v2_protocol``); decides ``CUED_SHORT_TOKEN_V2``.

V1 / V3 / V4 and the report-only readings (uncued pastes, cued hashes, Dec 7's spent 20 sentences) are
offline and re-computed in CI. V2 needs the pinned Stack Exchange raw pages (local only, as on Dec 6 /
Dec 7); its counts are read from the committed artifact.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import CUED_SHORT_RANDOM_TOKEN_V2, _RUN_RE, _strip_span
from ops_copilot.secret_entropy_eval import NEGATIVE_FILES, _texts
from ops_copilot.short_cue_eval import redacted
from ops_copilot.short_token_eval import QUERY_FILES, SE_ANSWER_CHARS


def _patterns():
    from ops_copilot.explain_redact import CUED_V2_PATTERNS, SENSITIVE_PATTERNS

    return SENSITIVE_PATTERNS, CUED_V2_PATTERNS


def _secrets() -> list[tuple[str, str]]:
    return P.short_secrets(P.SHORT_FAMILIES, V.N_PER_FAMILY, V.V2_TEST_SEED)


def pasted(templates, label: str) -> dict[str, Any]:
    """Seed 8080 secrets pasted into ``templates``: caught = the redacted sentence no longer holds the secret."""
    shipped, v2 = _patterns()
    fam: dict[str, dict[str, int]] = {}
    tpl: dict[str, dict[str, int]] = {}
    missed: Counter = Counter()
    for f, s in _secrets():
        for t in templates:
            q = t.format(s=s).lower()
            a, b = s not in redacted(q, shipped), s not in redacted(q, v2)
            for d, k in ((fam, f), (tpl, t)):
                r = d.setdefault(k, {"n": 0, "caught_shipped": 0, "caught_v2": 0})
                r["n"] += 1
                r["caught_shipped"] += a
                r["caught_v2"] += b
            if not b:
                missed[s] += 1
    n = sum(r["n"] for r in fam.values())
    return {"set": label, "n": n, "by_family": fam, "by_template": tpl,
            "n_secrets_missed": len(missed), "missed_examples": sorted(missed)[:10],
            "rate_shipped": round(sum(r["caught_shipped"] for r in fam.values()) / n, 4),
            "rate_v2": round(sum(r["caught_v2"] for r in fam.values()) / n, 4)}


def changed(sentences) -> dict[str, Any]:
    shipped, v2 = _patterns()
    ch = [s for s in sentences if redacted(s, v2) != redacted(s, shipped)]
    return {"n": len(sentences), "changed": ch}


def over_redaction() -> dict[str, Any]:
    from ops_copilot.explain_redact import find_sensitive

    shipped, v2 = _patterns()
    out = {}
    for label, path in {**QUERY_FILES, **NEGATIVE_FILES}.items():
        xs = list(_texts(path))
        ch = [x for x in xs if find_sensitive(x.lower(), patterns=v2) != find_sensitive(x.lower(), patterns=shipped)]
        out[label] = {"n": len(xs), "changed": ch}
    return out


def outside(raw_dir: Path, split: str = "test") -> dict[str, Any]:
    """Dec 7 extraction of Stack Exchange letter+digit 8-11 character tokens, judged by the v2 detector."""
    from ops_copilot.qa_translation import clean_markdown, is_test

    d = CUED_SHORT_RANDOM_TOKEN_V2
    n = n_cued = 0
    flagged: list[str] = []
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
                        if d.cued(words):
                            n_cued += 1
                            if d.is_random(t):
                                flagged.append(t)
                    words.append(t)
    return {"split": split, "n_tokens": n, "n_cued": n_cued, "n_flagged": len(flagged),
            "rate": round(len(flagged) / max(n, 1), 4), "flagged_distinct": sorted(Counter(flagged))}


def decide(p1: dict, out: dict, ben: dict, over: dict) -> dict[str, Any]:
    checks = {
        "V1": p1["rate_v2"] >= V.V2_MIN_CUED_RECALL,
        "V2": out["rate"] <= V.V2_MAX_OUTSIDE_FPR,
        "V3": len(ben["changed"]) <= V.V2_MAX_BENIGN_FLAGS,
        "V4": sum(len(r["changed"]) for r in over.values()) == 0,
    }
    res = {"checks": checks}
    res["ships"] = V.ships(res)
    return res


def offline() -> dict[str, Any]:
    from ops_copilot.explain_eval import RANDOM_TOKEN_TEMPLATES

    return {"cued": pasted(C.CUED_TEMPLATES + V.NEW_TEMPLATES, "P1 cued (24 templates)"),
            "uncued": pasted(RANDOM_TOKEN_TEMPLATES, "uncued (report only)"),
            "benign": changed(V.BENIGN_CUED_V2), "hashes": changed(V.HASH_CUED),
            "dec7_spent": changed(C.BENIGN_CUED), "over_redaction": over_redaction()}


def run(raw_dir: Path) -> dict[str, Any]:
    a = offline()
    a["outside"] = outside(raw_dir)
    a["result"] = decide(a["cued"], a["outside"], a["benign"], a["over_redaction"])
    return a
