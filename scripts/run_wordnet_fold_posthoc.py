#!/usr/bin/env python3
"""Post-hoc reading of the Dec 16 WordNet fold run (selects nothing; the knob already ships off).

For every held-out ANSWER row (report only: the verdict is committed) and every dev10 row, each word of the
query the corpus does not know is classified by why the frozen fold leaves it alone:

- ``excluded``: lag / bounce / reboot (protocol rule);
- ``no first-sense corpus synonym``: the word (or its morphy bases) is not a key of the mutual-first-sense table;
- ``ambiguous``: more than one corpus word qualifies;
- ``rewritten``: the fold maps it.

It also reports, from the SHA-pinned WordNet source when available, the rank of the first synset a word
shares with any corpus word (any part of speech), i.e. how far the first-sense rule was from reaching it.
-> artifacts/wordnet_fold_posthoc.{json,md}
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ops_copilot import wordnet_fold_protocol as P  # noqa: E402
from ops_copilot.corpus import Corpus  # noqa: E402
from ops_copilot.text import STOPWORDS  # noqa: E402
from ops_copilot.word_vectors import corpus_words  # noqa: E402
from ops_copilot.wordnet_fold import POS_FILES, WordNetFold, _TOKEN_RE, parse_data, parse_index  # noqa: E402

ART = ROOT / "artifacts"


def _load(rel: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text().splitlines() if x.strip()]


def nearest_rank(word: str, fold: WordNetFold, data: dict, index: dict, targets: set[str]) -> dict | None:
    """Smallest max(word rank, target rank) over synsets shared with a corpus word (1-based), any POS."""
    best = None
    for base in [word] + fold.bases_any(word):
        for pos in POS_FILES:
            for r, off in enumerate(index[pos].get(base, []), 1):
                for lemma in data[pos][off]:
                    if lemma in targets and lemma != base:
                        tr = index[pos][lemma].index(off) + 1
                        cand = {"base": base, "target": lemma, "pos": pos, "rank": r, "target_rank": tr}
                        if best is None or max(r, tr) < max(best["rank"], best["target_rank"]):
                            best = cand
    return best


def classify(q: str, fold: WordNetFold, wn) -> list[dict]:
    out = []
    mapped = {a for a, _ in fold.apply(q).mappings}
    for m in _TOKEN_RE.finditer(q):
        w = m.group(0).lower()
        if any(ch.isdigit() or ch == "_" for ch in w) or w in STOPWORDS or fold.known(w):
            continue
        if w in P.EXCLUDED:
            why = "excluded"
        elif w in mapped:
            why = "rewritten"
        else:
            found = fold.targets(fold.bases(w))
            why = "ambiguous" if len(found) > 1 else "no first-sense corpus synonym"
        row = {"word": w, "why": why}
        if wn is not None and why != "excluded":
            row["nearest"] = nearest_rank(w, fold, *wn)
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wordnet", default=None, help="SHA-pinned wordnet.zip (optional: adds nearest ranks)")
    args = ap.parse_args(argv)
    texts = [f"{c.title} {c.text}" for c in Corpus().chunks]
    fold = WordNetFold(texts)
    wn = None
    if args.wordnet:
        with zipfile.ZipFile(args.wordnet) as zf:
            rd = lambda n: io.TextIOWrapper(zf.open(f"wordnet/{n}"), encoding="utf-8")  # noqa: E731
            data = {p: parse_data(rd(f"data.{n}")) for p, n in POS_FILES.items()}
            index = {p: parse_index(rd(f"index.{n}")) for p, n in POS_FILES.items()}
        wn = (data, index, set(corpus_words(texts)) - P.EXCLUDED)
    run = json.loads((ART / "wordnet_fold.json").read_text())
    para = {r["id"]: r for r in _load("data/golden/paraphrase_questions.jsonl")}
    rows = [{"set": "heldout", "id": i, "query": para[i]["query"]} for i in run["heldout_ids"]]
    rows += [{"set": "dev10", "id": r["id"], "query": r["query"]} for r in _load(P.DEV10_FILE)]
    for r in rows:
        r["words"] = classify(r["query"], fold, wn)
    tally: dict[str, dict[str, int]] = {}
    for r in rows:
        for w in r["words"]:
            t = tally.setdefault(r["set"], {})
            t[w["why"]] = t.get(w["why"], 0) + 1
    (ART / "wordnet_fold_posthoc.json").write_text(json.dumps({"rows": rows, "tally": tally}, indent=2) + "\n")
    lines = ["# WordNet fold post-hoc (2026-12-16; selects nothing)", "",
             "Unknown query words by why the frozen fold leaves them; `nearest` = the first synset the word shares "
             "with a corpus word (word sense rank / corpus word sense rank).", "",
             "| set | why | words |", "| :--- | :--- | ---: |"]
    for s, t in tally.items():
        for why, n in sorted(t.items()):
            lines.append(f"| {s} | {why} | {n} |")
    lines += ["", "| set | id | word | why | nearest |", "| :--- | :--- | :--- | :--- | :--- |"]
    for r in rows:
        for w in r["words"]:
            n = w.get("nearest")
            near = f"{n['target']} ({n['pos']}, {n['rank']} / {n['target_rank']})" if n else "-"
            lines.append(f"| {r['set']} | `{r['id']}` | {w['word']} | {w['why']} | {near} |")
    (ART / "wordnet_fold_posthoc.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
