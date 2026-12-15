"""Pre-registered protocol for the ops-usage vector backoff (frozen 2026-12-15).

Written after the table was built and the design grid ran, and before any eval row, swap or
held-out row was scored with a ``use_ops_vectors`` arm. Disclosure, in full: the design grid read
the 63 novel dev words of the dev synonym pairs (``ops_vectors_design``,
``artifacts/ops_vectors_design.md``) and picked window 1 with the ``cos_cooc`` rank (8 of 63
top-1 hits) and the floor 0.65 (1 hit, 1 miss above it). Before that, probes on the same dev words
compared windows and ranks; they did not change the rules or the grid. No held-out pair, no
held-out word, no dev10 row and no other eval row was looked up in the table or scored with an arm.
Held-out words are not in any hand-written list: the model is learned from dump text only.

Arms (one neighbour per word, chained last after the existing noun backoffs, all off by default,
so the vectors are the only noun backoff in every arm):

* ``design_known`` / ``design_lone`` / ``design_all``: ``min_cos`` = 0.65, the design floor.
* ``wide_lone`` / ``wide_all``: ``min_cos`` = 0.45, the highest floor on the design curve that
  keeps 6 of the 8 dev hits (14 dev misses also clear it). Read from the committed curve, not tuned.

Calibration and confirm as on Nov 23 (``dupe_paraphrase_protocol``): golden + dev2-dev6 + dev8
(320 rows) and the swap null control's 384 swaps; eligible = opens no more must-refuse rows, swap
pass rate up by at most ``MAX_SWAP_RISE``, no new wrong-evidence answer, at least ``MIN_GAIN_CAL``
more ANSWER rows; pick = largest gain, then lower swap rate, then earlier arm. Nothing picked means
no confirm and dev10 stays unseen. Confirm, once: dev10 (unseen) + dev7 + synonym_fresh + the
203-row robustness set, swaps by the shipped default, ``CONFIRM_DRAWS`` per term, new seed
``CONFIRM_SEED``, the 114 attribute traps. Ships on only if ``dupe_paraphrase_protocol.ships``.

Report-only readings, written now and decided nothing (run after the calibration is committed):

1. **Held-out ANSWER** (9 rows of the 203-row set): answered by the shipped default and by
   ``READOUT_ARM`` (``design_all`` and ``wide_all``, the widest scope at each floor), whatever
   the calibration says. dev10 is not read by this.
2. **Intrinsic held-out pairs**: ``heldout_items`` (novel held-out words of the held-out pairs)
   looked up in the table with the design reading (``ops_vectors_design.read``): top-1 hits, hits
   within the top 3, and hits that clear 0.65 and 0.45, next to the dev rates.

Expectation (written before any arm was scored): no arm is eligible. At 0.65 the table maps almost
no dev word, so the design arms should gain 0-1 rows; the wide arms map more words but 14 of 20 dev
top-1 neighbours above 0.45 are wrong, so they should raise random swaps answered past the +0.01
budget, as every earlier synonym resource did. Held-out ANSWER stays 0 of 9 for every readout arm.
Intrinsic held-out top-1 hits around the dev rate (8 of 63, about 13%).
"""

from __future__ import annotations

from ops_copilot import dupe_paraphrase_protocol as _nov23
from ops_copilot.synonym_split import HELDOUT, PAIR_SEP, load_split
from ops_copilot.text import content_tokens, normalize_text

_ON = {"use_ops_vectors": True}
DESIGN_FLOOR = 0.65
WIDE_FLOOR = 0.45
ARMS: dict[str, dict] = {
    "shipped": {},
    "design_known": {**_ON, "ops_vectors_min_cos": DESIGN_FLOOR, "ops_vectors_scope": "known"},
    "design_lone": {**_ON, "ops_vectors_min_cos": DESIGN_FLOOR, "ops_vectors_scope": "lone"},
    "design_all": {**_ON, "ops_vectors_min_cos": DESIGN_FLOOR, "ops_vectors_scope": "all"},
    "wide_lone": {**_ON, "ops_vectors_min_cos": WIDE_FLOOR, "ops_vectors_scope": "lone"},
    "wide_all": {**_ON, "ops_vectors_min_cos": WIDE_FLOOR, "ops_vectors_scope": "all"},
}
READOUT_ARMS = ("design_all", "wide_all")
CAL_FILES = _nov23.CAL_FILES
SWAP_BASE_FILES = _nov23.SWAP_BASE_FILES
DEV10_FILE = _nov23.DEV10_FILE
CONFIRM_FILES = _nov23.CONFIRM_FILES
TRAP_FILES = _nov23.TRAP_FILES
CAL_DRAWS = _nov23.CAL_DRAWS
CAL_SEED = _nov23.CAL_SEED
CONFIRM_DRAWS = 3
CONFIRM_SEED = 1215
MIN_GAIN_CAL = _nov23.MIN_GAIN_CAL
MIN_GAIN_CONFIRM = _nov23.MIN_GAIN_CONFIRM
MAX_SWAP_RISE = _nov23.MAX_SWAP_RISE

gain = _nov23.gain
swap_rise = _nov23.swap_rise
eligible = _nov23.eligible
ships = _nov23.ships


def pick(scores: dict[str, dict], new_wrong: dict[str, int]) -> str | None:
    """Arm picked from ``{arm: NullScore.as_dict()}`` (same rule as Nov 23, over this module's arms)."""
    ref = scores["shipped"]
    best, best_key = None, None
    for i, name in enumerate(ARMS):
        if name == "shipped" or name not in scores:
            continue
        if not eligible(scores[name], ref, new_wrong.get(name, 0)):
            continue
        key = (-gain(scores[name], ref), scores[name]["rates"]["null_pass_rate"], i)
        if best_key is None or key < best_key:
            best, best_key = name, key
    return best


def heldout_items(split: dict | None = None) -> list[dict]:
    """(pair, held-out word, key content words) for every novel held-out word of every held-out pair."""
    split = split or load_split()
    held = set(split["heldout_words"])
    out = []
    for pair in split[f"{HELDOUT}_pairs"]:
        key, repl = (s.strip() for s in pair.split(PAIR_SEP, 1))
        key_toks = set(content_tokens(normalize_text(key)))
        for tok in content_tokens(normalize_text(repl)):
            if tok in held and tok not in key_toks:
                out.append({"pair": pair, "word": tok, "key": sorted(key_toks)})
    return out
