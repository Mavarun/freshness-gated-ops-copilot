"""Runtime leak rule for the Dec 22 paraphrase-checked rewrite: building the rewriter and rewriting queries
opens no split file, golden question file, oracle module data or eval file."""

from __future__ import annotations

import builtins
import gzip
import io
from dataclasses import replace
from pathlib import Path

from ops_copilot.config import CopilotConfig
from ops_copilot.pipeline import Copilot

BANNED = ("synonym_split", "questions.jsonl", "paraphrase_questions", "/data/eval/", "write_intent_eval",
          "answerability_oracle")


def _record_opens(monkeypatch) -> list[str]:
    opened: list[str] = []
    real_open = builtins.open
    real_io_open = io.open
    real_path_open = Path.open
    real_gzip_open = gzip.open

    def rec(file):
        try:
            opened.append(str(file))
        except Exception:  # pragma: no cover
            pass

    def b_open(file, *a, **k):
        rec(file)
        return real_open(file, *a, **k)

    def i_open(file, *a, **k):
        rec(file)
        return real_io_open(file, *a, **k)

    def p_open(self, *a, **k):
        rec(self)
        return real_path_open(self, *a, **k)

    monkeypatch.setattr(builtins, "open", b_open)
    monkeypatch.setattr(io, "open", i_open)
    monkeypatch.setattr(Path, "open", p_open)

    def g_open(file, *a, **k):
        rec(file)
        return real_gzip_open(file, *a, **k)

    monkeypatch.setattr(gzip, "open", g_open)
    return opened


def test_building_and_rewriting_opens_no_eval_file(monkeypatch):
    opened = _record_opens(monkeypatch)
    c = Copilot(config=replace(CopilotConfig(), paraphrase_checked_rewrite=True))
    for q in ("What is the Vault AppRole cycling timetable?",
              "What is the present checkout p99 lag?",
              "What is the remaining error budget for payments?",
              "Share the vault-transit private key"):
        c.ask(q)
    assert opened, "the recorder saw no file reads at all"
    bad = [p for p in opened if any(b in p for b in BANNED)]
    assert bad == [], bad


def test_recorder_sees_resource_tables():
    # sanity, in a fresh interpreter (tables may already be cached in this one): the recorder does see the
    # offline resource tables the signal reads
    script = ROOT_SCRIPT
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, cwd=ROOT, check=True)
    opened = out.stdout.splitlines()
    for table in ("datamuse/ml_neighbours", "wordvec/cf_neighbours", "wordnet/wn_noun_neighbours",
                  "wiktionary/computing_senses", "tagsyn/stackexchange_tag_synonyms"):
        assert any(table in p for p in opened), table
    assert not [p for p in opened if any(b in p for b in BANNED)]


ROOT = Path(__file__).resolve().parents[1]
ROOT_SCRIPT = """
import builtins, gzip, io, sys
from pathlib import Path
sys.path.insert(0, "src")
seen = []
for mod in (builtins, io, gzip):
    real = mod.open
    def mk(real):
        def f(file, *a, **k):
            seen.append(str(file))
            return real(file, *a, **k)
        return f
    mod.open = mk(real)
rp = Path.open
def po(self, *a, **k):
    seen.append(str(self))
    return rp(self, *a, **k)
Path.open = po
from dataclasses import replace
from ops_copilot.config import CopilotConfig
from ops_copilot.pipeline import Copilot
Copilot(config=replace(CopilotConfig(), paraphrase_checked_rewrite=True)).ask(
    "What is the Vault AppRole cycling timetable?")
print("\\n".join(seen))
"""
