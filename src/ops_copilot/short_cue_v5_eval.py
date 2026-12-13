"""One run of the Dec 13 pre-registered context rule (``short_cue_v5_protocol``); decides ``CUED_SHORT_TOKEN_V5``.

S1 / S3 / S4 / S5 and the report-only readings (uncued pastes, cued hashes, N2 by frame, the spent Dec 7-10 sets,
v2 on the same sets) are offline and re-computed in CI. S2 needs the pinned Stack Exchange raw pages (local only);
its counts are read from the committed artifact.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ops_copilot import short_cue_protocol as C
from ops_copilot import short_cue_v2_protocol as V2
from ops_copilot import short_cue_v3_protocol as V3
from ops_copilot import short_cue_v4_protocol as V4
from ops_copilot import short_cue_v5_protocol as V
from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import _RUN_RE, _strip_span, cued_v5
from ops_copilot.secret_entropy_eval import NEGATIVE_FILES, _texts
from ops_copilot.short_cue_eval import redacted
from ops_copilot.short_token_eval import QUERY_FILES, SE_ANSWER_CHARS

ARMS = ("shipped", "v2", "v5")


def _patterns() -> dict[str, tuple]:
    from ops_copilot.explain_redact import CUED_V2_PATTERNS, CUED_V5_PATTERNS, SENSITIVE_PATTERNS

    return {"shipped": SENSITIVE_PATTERNS, "v2": CUED_V2_PATTERNS, "v5": CUED_V5_PATTERNS}


def _secrets() -> list[tuple[str, str]]:
    return P.short_secrets(P.SHORT_FAMILIES, V.N_PER_FAMILY, V.V5_TEST_SEED)


def pasted(templates, label: str) -> dict[str, Any]:
    """Seed 13131 secrets pasted into ``templates``: caught = the redacted sentence no longer holds the secret."""
    pats = _patterns()
    fam: dict[str, dict[str, int]] = {}
    per_t = {t: {k: 0 for k in pats} for t in templates}
    for f, s in _secrets():
        r = fam.setdefault(f, {"n": 0, **{f"caught_{k}": 0 for k in pats}})
        for t in templates:
            q = t.format(s=s).lower()
            r["n"] += 1
            for k, p in pats.items():
                hit = s not in redacted(q, p)
                r[f"caught_{k}"] += hit
                per_t[t][k] += hit
    n = sum(r["n"] for r in fam.values())
    out = {"set": label, "n": n, "by_family": fam, "by_template": per_t}
    for k in pats:
        out[f"rate_{k}"] = round(sum(r[f"caught_{k}"] for r in fam.values()) / n, 4)
    return out


def changed(sentences) -> dict[str, Any]:
    pats = _patterns()
    base = {s: redacted(s, pats["shipped"]) for s in sentences}
    return {"n": len(sentences), **{k: [s for s in sentences if redacted(s, pats[k]) != base[s]] for k in ("v2", "v5")}}


def by_frame(ben: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for lo, hi, name in V.FRAMES:
        part = set(V.BENIGN_CUED_V5[lo:hi])
        out[name] = {"n": hi - lo, **{k: sum(s in part for s in ben[k]) for k in ("v2", "v5")}}
    return out


def over_redaction() -> dict[str, Any]:
    from ops_copilot.explain_redact import find_sensitive

    pats = _patterns()
    out = {}
    for label, path in {**QUERY_FILES, **NEGATIVE_FILES}.items():
        xs = list(_texts(path))
        ch = [x for x in xs
              if find_sensitive(x.lower(), patterns=pats["v5"]) != find_sensitive(x.lower(), patterns=pats["shipped"])]
        out[label] = {"n": len(xs), "changed": ch}
    return out


def outside(raw_dir: Path, split: str = "test") -> dict[str, Any]:
    """Dec 7 extraction of Stack Exchange letter+digit 8-11 character tokens, judged by the v5 detector."""
    from ops_copilot.qa_translation import clean_markdown, is_test

    d = cued_v5()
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
                            if d.is_random(t) and not d.prep_object(words):
                                flagged.append(t)
                    words.append(t)
    return {"split": split, "n_tokens": n, "n_cued": n_cued, "n_flagged": len(flagged),
            "rate": round(len(flagged) / max(n, 1), 4), "flagged_distinct": sorted(Counter(flagged))}


def decide(p1: dict, p3: dict, out: dict, ben: dict, over: dict) -> dict[str, Any]:
    loss = round(p3["rate_v2"] - p3["rate_v5"], 4)
    checks = {
        "S1": p1["rate_v5"] >= V.V5_MIN_CUED_RECALL,
        "S2": out["rate"] <= V.V5_MAX_OUTSIDE_FPR,
        "S3": len(ben["v5"]) <= V.V5_MAX_BENIGN_FLAGS,
        "S4": sum(len(r["changed"]) for r in over.values()) == 0,
        "S5": loss <= V.V5_MAX_FRESH_TEMPLATE_LOSS,
    }
    res = {"checks": checks, "fresh_template_loss": loss}
    res["ships"] = V.ships(res)
    return res


def offline() -> dict[str, Any]:
    from ops_copilot.explain_eval import RANDOM_TOKEN_TEMPLATES

    ben = changed(V.BENIGN_CUED_V5)
    return {"cued": pasted(C.CUED_TEMPLATES + V2.NEW_TEMPLATES, "P1 cued (24 spent templates)"),
            "fresh_templates": pasted(V.FRESH_TEMPLATES_V5, "P3 fresh paste templates (24)"),
            "uncued": pasted(RANDOM_TOKEN_TEMPLATES, "uncued (report only)"),
            "benign": ben, "benign_by_frame": by_frame(ben), "hashes": changed(V2.HASH_CUED),
            "spent": changed(C.BENIGN_CUED + V2.BENIGN_CUED_V2 + V3.BENIGN_CUED_V3 + V4.BENIGN_CUED_V4),
            "over_redaction": over_redaction()}


def run(raw_dir: Path) -> dict[str, Any]:
    a = offline()
    a["outside"] = outside(raw_dir)
    a["result"] = decide(a["cued"], a["fresh_templates"], a["outside"], a["benign"], a["over_redaction"])
    return a
