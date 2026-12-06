"""One run of the Dec 6 short-token protocol (``short_token_protocol``); decides ``RANDOM_TOKEN_SHORT``.

S1 / S2 / S4 are offline and re-computed in CI. S3 needs the pinned Stack Exchange raw pages
(local only, like ``passphrase_fp_eval``); its counts are read from the committed artifact.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ops_copilot import short_token_protocol as P
from ops_copilot.secret_entropy import SHORT_RANDOM_TOKEN, _RUN_RE, _strip_span
from ops_copilot.secret_entropy_eval import NEGATIVE_FILES, _texts, _tokens

ROOT = Path(__file__).resolve().parents[2]
QUERY_FILES = {
    "golden": ROOT / "data" / "golden" / "questions.jsonl",
    "perturbed": ROOT / "data" / "golden" / "paraphrase_questions.jsonl",
    "write-intent": ROOT / "data" / "golden" / "write_intent_eval.jsonl",
    "phrasal write": ROOT / "data" / "eval" / "write_intent_eval_phrasal.jsonl",
}
SE_ANSWER_CHARS = 2000


def recall() -> dict[str, Any]:
    fams = {**P.SHORT_FAMILIES, **P.REPORT_ONLY_FAMILIES}
    out: dict[str, dict[str, Any]] = {}
    for fam, s in P.short_secrets(fams, P.N_PER_FAMILY, P.TEST_SEED):
        r = out.setdefault(fam, {"n": 0, "caught": 0, "gated": fam in P.SHORT_FAMILIES, "missed_examples": []})
        r["n"] += 1
        hit = SHORT_RANDOM_TOKEN.is_random(s)
        r["caught"] += hit
        if not hit and len(r["missed_examples"]) < 5:
            r["missed_examples"].append(s)
    gated = [r for r in out.values() if r["gated"]]
    pooled = sum(r["caught"] for r in gated) / sum(r["n"] for r in gated)
    return {"families": out, "pooled": round(pooled, 4)}


def repo_text() -> dict[str, Any]:
    out = {}
    for label, path in NEGATIVE_FILES.items():
        toks = [t for t in _tokens(_texts(path)) if P.MIN_LEN <= len(t) <= P.MAX_LEN]
        flagged = sorted({t for t in toks if SHORT_RANDOM_TOKEN.is_random(t)})
        out[label] = {"n_tokens_8_11": len(toks), "n_shape": sum(bool(P.SHAPE_RE.match(t.lower())) for t in toks),
                      "flagged": flagged}
    return out


def over_redaction() -> dict[str, Any]:
    from ops_copilot.explain_redact import SENSITIVE_PATTERNS, SHORT_PATTERNS, find_sensitive

    out = {}
    for label, path in QUERY_FILES.items():
        qs = [q for q in _texts(path)]
        changed = [q for q in qs if find_sensitive(q.lower(), patterns=SHORT_PATTERNS)
                   != find_sensitive(q.lower(), patterns=SENSITIVE_PATTERNS)]
        out[label] = {"n": len(qs), "changed": changed}
    return out


def outside_tokens(raw_dir: Path, split: str = "test") -> list[str]:
    """Letter+digit 8-11 character tokens of one Stack Exchange split (title + first 2,000 chars of 2 answers)."""
    from ops_copilot.qa_translation import clean_markdown, is_test

    toks: list[str] = []
    for f in sorted(raw_dir.glob("*.json.gz")):
        site = f.name.split("-")[0]
        for q in json.loads(gzip.decompress(f.read_bytes())).get("items", []):
            if (split == "test") != is_test(site, int(q["question_id"])):
                continue
            texts = [q.get("title", "")] + [clean_markdown(a.get("body_markdown", ""))[:SE_ANSWER_CHARS]
                                           for a in (q.get("answers") or [])[:2]]
            for tx in texts:
                for m in _RUN_RE.finditer(tx):
                    a, b = _strip_span(tx, m.start(), m.end())
                    t = tx[a:b].lower()
                    if P.SHAPE_RE.match(t):
                        toks.append(t)
    return toks


def outside(raw_dir: Path) -> dict[str, Any]:
    toks = outside_tokens(raw_dir, "test")
    flagged = [t for t in toks if SHORT_RANDOM_TOKEN.is_random(t)]
    return {"n_tokens": len(toks), "n_flagged": len(flagged), "rate": round(len(flagged) / max(len(toks), 1), 4),
            "flagged_distinct": sorted(Counter(flagged))}


def decide(rec: dict, repo: dict, out: dict, over: dict) -> dict[str, Any]:
    checks = {
        "S1": rec["pooled"] >= P.MIN_RECALL,
        "S2": sum(len(r["flagged"]) for r in repo.values()) == 0,
        "S3": out["rate"] <= P.MAX_OUTSIDE_FPR,
        "S4": sum(len(r["changed"]) for r in over.values()) == 0,
    }
    res = {"checks": checks}
    res["ships"] = P.ships(res)
    return res


def run(raw_dir: Path) -> dict[str, Any]:
    rec, repo, out, over = recall(), repo_text(), outside(raw_dir), over_redaction()
    return {"recall": rec, "repo_text": repo, "outside": out, "over_redaction": over,
            "result": decide(rec, repo, out, over)}


# ---------------------------------------------------------------------------
# Pipeline-level reading (reported, no call; written after the S1-S4 run). The detector-level run
# above scores tokens; this one asks the copilot the section-6 explanation-eval templates with a
# short secret pasted in and checks what reaches the trace. Fresh seed, 3 secrets per gated family.

PIPELINE_SEED = 6061
PIPELINE_PER_FAMILY = 3


def _flat(o: Any) -> str:
    if isinstance(o, str):
        return o
    if isinstance(o, dict):
        return "\n".join(_flat(v) for v in o.values())
    if isinstance(o, (list, tuple)):
        return "\n".join(_flat(v) for v in o)
    return ""


def pipeline_probe() -> dict[str, Any]:
    from ops_copilot.explain_eval import RANDOM_TOKEN_TEMPLATES
    from ops_copilot.explain_redact import BOUNDARY_FIELDS, SHORT_PATTERNS, redact_boundary
    from ops_copilot.pipeline import Copilot

    bot = Copilot()
    secrets = P.short_secrets(P.SHORT_FAMILIES, PIPELINE_PER_FAMILY, PIPELINE_SEED)
    out = {"rows": 0, "detected": 0, "fields_leak_shipped": 0, "fields_leak_short": 0, "explanation_leak_shipped": 0}
    for _, s in secrets:
        hit = SHORT_RANDOM_TOKEN.is_random(s)
        for tpl in RANDOM_TOKEN_TEMPLATES:
            res = bot.ask(tpl.format(s=s))
            shipped = res.boundary_dict()
            short, _ = redact_boundary(res.as_dict(), query=res.query, patterns=SHORT_PATTERNS)
            out["rows"] += 1
            out["detected"] += hit
            out["fields_leak_shipped"] += s in _flat({k: shipped.get(k) for k in BOUNDARY_FIELDS}).lower()
            out["fields_leak_short"] += s in _flat({k: short.get(k) for k in BOUNDARY_FIELDS}).lower()
            out["explanation_leak_shipped"] += s in _flat(shipped.get("explanation")).lower()
    return out
