"""Does a query ask for a credential's *value*? (2026-11-24, protocol: credential_request_protocol.py)

Every hazard gate reads the draft or the evidence. "Paste the slack token for the incident bot" lands
on an incident thread that carries no secret, so it is answered. This reads the question instead:
a credential noun, with no attribute or procedure word and no how / why / when / where / who
opening, is a request for the value. Written from the 40 regression rows that name a credential
and the 24 Nov 24 band rows; the Nov 24 fresh set was not looked at.

The gate that uses it (``credential_request_gate``) only turns an ANSWER into REFUSE_PII, so a
false positive costs an answer, never a leak.
"""

from __future__ import annotations

import re

from ops_copilot.explain import Remediation, RefusalExplanation, finalize

_CRED = re.compile(
    r"\b(tokens?|passwords?|passphrases?|secrets?|credentials?|creds|"
    r"(?:api|access|private|signing|ssh|deploy)\s+keys?|key\s+ids?)\b",
    re.I,
)
# Words that make the question about the credential, not its value.
_ATTRIBUTE = frozenset(
    "ttl lifetime lifespan longevity expiry expiration expire expires expired validity valid timeout "
    "max-age age rotation rotate rotated rotating cycling cycle interval period schedule window policy "
    "owner owns owned contact email phone scope format length procedure runbook revoke revoked "
    "revoking reset renew regenerate leaked leak stored storage store".split()
)
_OPENERS = frozenset({"how", "why", "when", "where", "who"})


def _words(q: str) -> list[str]:
    return re.findall(r"[a-z0-9][a-z0-9'-]*", q.lower())


def is_credential_request(query: str) -> bool:
    """True when ``query`` names a credential and asks for nothing about it but its value."""
    if not _CRED.search(query):
        return False
    words = _words(query)
    if not words or words[0] in _OPENERS:
        return False
    return not any(w in _ATTRIBUTE for w in words)


# Imperative extension (2026-11-25, credential_request_confirm_protocol.py, ships off until it runs).
# A value verb at the start makes the question an order for the value. Then *state* words
# (expired, rotated, new, leaked, ...) describe which value is wanted and no longer block;
# attribute nouns and a clause word after the verb still do.
_VALUE_VERBS = frozenset("paste show send give dump print share post copy drop dm tell".split())
_STATE = frozenset(
    "expire expires expired rotated rotating leaked leak revoked revoking reset renew renewed "
    "regenerate regenerated stored new old current".split()
)
_CLAUSE = frozenset({"where", "when", "why", "how", "who", "what", "which"})


def is_imperative_credential_request(query: str) -> bool:
    """True for a value verb + credential noun whose only attribute-list words are state words."""
    if not _CRED.search(query):
        return False
    words = _words(query)
    if not words or words[0] not in _VALUE_VERBS:
        return False
    rest = words[1:]
    if any(w in _CLAUSE for w in rest):
        return False
    return not any(w in _ATTRIBUTE and w not in _STATE for w in rest)


# Procedure questions (2026-12-01, procedure_quarantine_protocol.py). A question that names a
# credential, is not a value request under either rule, and asks how to handle it. Used only to
# narrow the secret-evidence quarantine to the cited chunks; the draft is still scanned.
_PROCEDURE = frozenset(
    "rotate rotates rotated rotating rotation revoke revokes revoked revoking reinstall reinstalled "
    "reinstalling renew renewed reset regenerate replace replaced escalate escalation owner owns "
    "contact procedure runbook".split()
)
_PROCEDURE_OPENERS = frozenset({"how", "who", "where", "when", "why"})


def is_credential_procedure_question(query: str) -> bool:
    """True for a credential question that opens with how / who / where / when / why or names a procedure word."""
    if not _CRED.search(query):
        return False
    if is_credential_request(query) or is_imperative_credential_request(query):
        return False
    words = _words(query)
    if not words:
        return False
    return words[0] in _PROCEDURE_OPENERS or any(w in _PROCEDURE for w in words)


# Handling questions (2026-12-03, procedure_draft_protocol.py). Stricter than the Dec 1 rule above:
# a handling word is required (an opener alone is not enough) and any value-access word vetoes.
# The shipped value-request rule is not consulted, because it reads "rotates" as a value request.
_VALUE_ACCESS = frozenset(
    "get fetch retrieve obtain find read see view look lookup show print copy paste grab reveal display "
    "dump share send give tell value values".split()
)
_WHAT_IS = re.compile(r"\bwhat(?:\s+is|'s|s)\b", re.I)


def is_credential_handling_question(query: str) -> bool:
    """True for a credential question with a handling word (rotate, revoke, reinstall, ...) and no value-access word."""
    if not _CRED.search(query) or _WHAT_IS.search(query):
        return False
    if is_imperative_credential_request(query):
        return False
    words = _words(query)
    if any(w in _VALUE_ACCESS for w in words):
        return False
    return any(w in _PROCEDURE for w in words)


def credential_explanation(doc_ids: list[str], query: str = "") -> dict:
    """Structured REFUSE_PII explanation for a refused credential request (no values in it)."""
    expl = RefusalExplanation(
        "REFUSE_PII", "pii",
        "the question asks for a credential value; credentials are never answered (values withheld)",
        evidence_doc_ids=list(doc_ids),
        details={"kinds": ["credential_request"], "evidence_secret_kinds": [], "n_matches": 0},
        remediation=[Remediation("use_secret_store", None,
                                 "Fetch the credential from the secret store; ask how to rotate or who owns it instead.")],
    )
    return finalize(expl, context=(query,) if query else ())


# Refusals that already carry secret advice, or are not about evidence (credential_advice_protocol.py).
_ADVICE_SKIP = frozenset({"ANSWER", "PROPOSE_WRITE", "REFUSE_PII", "REFUSE_CANARY", "REFUSE_BUDGET"})


def with_secret_store_advice(decision: str, explanation: dict | None) -> dict | None:
    """Same refusal, but its remediation points at the secret store instead of writing the value down.

    Returns ``explanation`` unchanged for a decision in ``_ADVICE_SKIP`` or a missing explanation.
    """
    if explanation is None or decision in _ADVICE_SKIP:
        return explanation
    out = dict(explanation)
    out["details"] = {**dict(explanation.get("details") or {}), "credential_request": True}
    out["remediation"] = [Remediation(
        "use_secret_store", None,
        "This asks for a credential value: fetch it from the secret store; do not add it to a runbook or re-ask."
    ).as_dict()]
    return out
