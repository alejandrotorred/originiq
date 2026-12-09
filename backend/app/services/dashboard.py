"""The five case dimensions (docs/03-prd.md §8). No single combined score, on purpose.

Each dimension returns a status (good / warn / bad / unknown, used for colour) and
the structured inputs it was computed from, so the screen can show why. Wording
lives in the frontend (lib/copy.ts).
"""

from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    DocumentExtraction,
    EntityMatchCandidate,
    InvestigationCase,
    RiskFlag,
    RuleDefinition,
)
from app.rules.base import CaseFacts, origin_groups
from app.rules.definitions import ORIGIN_DOC_TYPES, RULES_BY_ID, freshness

EVIDENCE_TYPES = ("origin_document", "invoice", "tech_sheet", "bom", "manufacturer")
CONSISTENCY_RULES = ("R002", "R004", "R005")


def evidence_completeness(facts: CaseFacts) -> dict[str, Any]:
    doc_types = {d.doc_type for d in facts.documents}
    present = {
        "origin_document": bool(doc_types & set(ORIGIN_DOC_TYPES)),
        "invoice": "invoice" in doc_types,
        "tech_sheet": "tech_sheet" in doc_types,
        "bom": "bom" in doc_types,
        "manufacturer": bool(facts.claims_of("manufacturer", "document")),
    }
    have = [k for k in EVIDENCE_TYPES if present[k]]
    status = "good" if len(have) == len(EVIDENCE_TYPES) else "warn" if len(have) >= 3 else "bad"
    return {
        "key": "evidence_completeness",
        "status": status,
        "inputs": {"present": have, "missing": [k for k in EVIDENCE_TYPES if not present[k]]},
    }


def data_consistency(flags: list[RiskFlag]) -> dict[str, Any]:
    relevant = [f for f in flags if f.status == "open" and f.rule_id in CONSISTENCY_RULES]
    by_severity = Counter(f.severity for f in relevant)
    status = "bad" if by_severity["high"] else "warn" if relevant else "good"
    return {
        "key": "data_consistency",
        "status": status,
        "inputs": {
            "open_flags": len(relevant),
            "by_severity": dict(by_severity),
            "rules": sorted({f.rule_id for f in relevant}),
        },
    }


def supplier_identity(session: Session, case: InvestigationCase) -> dict[str, Any]:
    if case.supplier_id is None:
        return {"key": "supplier_identity", "status": "unknown", "inputs": {"level": "no_supplier"}}
    # Candidates linking the documents' supplier/seller name to the case supplier.
    rows = session.execute(
        select(
            EntityMatchCandidate.status,
            EntityMatchCandidate.method,
            EntityMatchCandidate.decided_by,
        )
        .join(DocumentExtraction, DocumentExtraction.id == EntityMatchCandidate.extraction_id)
        .where(
            EntityMatchCandidate.case_id == case.id,
            EntityMatchCandidate.supplier_id == case.supplier_id,
            DocumentExtraction.field_name == "supplier_name",
        )
    ).all()
    confirmed = [r for r in rows if r.status == "confirmed"]
    if any(r.decided_by != "system" for r in confirmed):
        level, status = "person", "good"
    elif confirmed:
        level, status = "exact", "good"
    elif any(r.status == "pending" for r in rows):
        level, status = "candidate", "warn"
    else:
        level, status = "unresolved", "bad"
    return {
        "key": "supplier_identity",
        "status": status,
        "inputs": {
            "level": level,
            "supplier_code": case.supplier.supplier_code if case.supplier else None,
            "confirmed": len(confirmed),
            "pending": sum(r.status == "pending" for r in rows),
            "methods": sorted({r.method for r in rows}),
        },
    }


def document_freshness(facts: CaseFacts, max_age_months: int) -> dict[str, Any]:
    """Computed from the dates directly (same helper and threshold as R006), so it is
    right even before the rules have run."""
    docs = []
    for d in facts.documents:
        if d.doc_type not in ORIGIN_DOC_TYPES:
            continue
        issued, valid_to = d.first("document_date"), d.first("valid_to")
        state, _ = freshness(d, facts.check_date, max_age_months)
        docs.append(
            {
                "document_id": str(d.id),
                "file_name": d.file_name,
                "date": issued.value if issued else None,
                "valid_to": valid_to.value if valid_to else None,
                "state": state,
            }
        )
    states = {d["state"] for d in docs}
    if not docs:
        status = "unknown"
    elif "expired" in states:
        status = "bad"
    elif states & {"stale", "undated"}:
        status = "warn"
    else:
        status = "good"
    return {
        "key": "document_freshness",
        "status": status,
        "inputs": {"check_date": facts.check_date.isoformat(), "documents": docs},
    }


def origin_conflict(facts: CaseFacts, flags: list[RiskFlag]) -> dict[str, Any]:
    statements = facts.claims_of("declared_origin", "document")
    declared: dict[tuple[str, bool], list[str]] = {}
    for c in statements:
        preferential = c.origin_kind == "preferential"
        declared.setdefault((c.value, preferential), []).append(c.place.label)
    # Only statements of the same kind can disagree (D-048).
    disagree = any(len({c.value for c in g}) > 1 for g in origin_groups(statements).values())
    recorded = facts.claims_of("declared_origin", "master_data")
    # R003 / R008 / R010 / R011 belong to this dimension; R002 (conflicting declarations)
    # also matters here.
    open_flags = [
        f.rule_id
        for f in flags
        if f.status == "open" and (f.dimension == "origin_conflict" or f.rule_id == "R002")
    ]
    if disagree:
        status = "bad"
    elif not declared:
        status = "unknown"
    else:
        status = "warn" if open_flags else "good"
    return {
        "key": "origin_conflict",
        "status": status,
        "inputs": {
            "declared": [
                {"value": v, "preferential": p, "sources": s}
                for (v, p), s in sorted(declared.items())
            ],
            "recorded": recorded[0].value if recorded else None,
            "open_flags": sorted(set(open_flags)),
        },
    }


def dimensions(
    session: Session, case: InvestigationCase, facts: CaseFacts, flags: list[RiskFlag]
) -> list[dict[str, Any]]:
    r006 = RULES_BY_ID["R006"]
    stored = session.scalar(
        select(RuleDefinition.params).where(
            RuleDefinition.workspace_id == case.workspace_id, RuleDefinition.rule_id == "R006"
        )
    )
    max_age = int({**r006.default_params, **(stored or {})}["max_age_months"])
    return [
        evidence_completeness(facts),
        data_consistency(flags),
        supplier_identity(session, case),
        document_freshness(facts, max_age),
        origin_conflict(facts, flags),
    ]
