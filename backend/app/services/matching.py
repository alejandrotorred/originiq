"""Link names and part numbers found in documents to suppliers and products (D-007).

Order of trust, in plain words:
1. Exact identifier: the part number on the document equals a product identifier
   (after normalisation, e.g. "VP-LG500" == "VPLG500"). Confirmed automatically.
2. Same normalised name: "Tessaline Trading Ltd" == "tessaline trading". A strong
   candidate, but a person confirms it: two companies can share a name.
3. Similar: names or codes that are close but not equal ("TVPS4810B" vs "TVPS4810").
   Shown with the similarity score and what differs; a person decides.
Below MIN_SIMILARITY nothing is proposed: the mention is shown as "no match".

A wrong merge is worse than a missed one in compliance, so only (1) is automatic.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from difflib import SequenceMatcher
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AuditLog,
    CaseEvent,
    Document,
    DocumentExtraction,
    EntityMatchCandidate,
    InvestigationCase,
    Product,
    Supplier,
)

MIN_SIMILARITY = 0.80
MAX_CANDIDATES_PER_MENTION = 3
SAME_NAME_SCORE = Decimal("0.950")
SIMILAR_NAME_CAP = Decimal("0.940")
EXACT_ID_SCORE = Decimal("1.000")
SYSTEM_ACTOR = "system"

# Which extracted fields name a supplier, and which name a product.
SUPPLIER_FIELDS = ("supplier_name", "manufacturer_name")
PRODUCT_FIELDS = ("part_number",)

MatchDecision = Literal["confirm", "reject"]


class MatchProblem(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- pure scoring


def similarity(a: str, b: str) -> float:
    """0..1, how alike two normalised strings are (difflib ratio: 2 x common / total)."""
    return SequenceMatcher(None, a, b).ratio()


@dataclass(frozen=True)
class Proposal:
    entity_id: uuid.UUID
    method: str
    score: Decimal
    features: dict[str, Any]


def score_supplier(mention: str, names: list[tuple[str, str]]) -> tuple[str, Decimal, dict] | None:
    """Best way a supplier's names match a mention.

    names = [(normalised name, "legal name" or "alias ...")]. Returns (method, score,
    features), or None if nothing is close enough.
    """
    best: tuple[str, Decimal, dict] | None = None
    for name, via in names:
        if not name:
            continue
        if name == mention:
            return (
                "normalized_name",
                SAME_NAME_SCORE,
                {"matched_name": name, "matched_via": via, "rule": "same normalised name"},
            )
        ratio = similarity(mention, name)
        # A near name never outranks an identical one: cap its score below SAME_NAME_SCORE.
        score = min(Decimal(f"{ratio:.3f}"), SIMILAR_NAME_CAP)
        if ratio >= MIN_SIMILARITY and (best is None or score > best[1]):
            best = (
                "similarity",
                score,
                {
                    "matched_name": name,
                    "matched_via": via,
                    "rule": "similar name",
                    "ratio": round(ratio, 3),
                },
            )
    return best


def score_product(
    mention: str, identifiers: list[tuple[str, str]]
) -> tuple[str, Decimal, dict] | None:
    """Best way a product's identifiers match a part number. identifiers = [(scheme, value)]."""
    best: tuple[str, Decimal, dict] | None = None
    for scheme, value in identifiers:
        if value == mention:
            return (
                "exact_id",
                EXACT_ID_SCORE,
                {"matched_identifier": value, "scheme": scheme, "rule": "same identifier"},
            )
        ratio = similarity(mention, value)
        if ratio >= MIN_SIMILARITY and (best is None or ratio > best[1]):
            best = (
                "similarity",
                Decimal(f"{ratio:.3f}"),
                {
                    "matched_identifier": value,
                    "scheme": scheme,
                    "rule": "similar identifier",
                    "difference": describe_difference(mention, value),
                },
            )
    return best


def describe_difference(mention: str, value: str) -> str:
    """Short human text: what the document has that the record does not, and vice versa."""
    extra, missing = [], []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, mention, value).get_opcodes():
        if op in ("replace", "delete"):
            extra.append(mention[i1:i2])
        if op in ("replace", "insert"):
            missing.append(value[j1:j2])
    parts = []
    if extra:
        parts.append(f"document has extra '{''.join(extra)}'")
    if missing:
        parts.append(f"record has '{''.join(missing)}'")
    return "; ".join(parts) or "same"


def effective_value(extraction: DocumentExtraction) -> str | None:
    """The value later steps use: the reviewer's correction, else the machine's reading.

    A rejected field is not used at all.
    """
    if extraction.review_status == "rejected":
        return None
    if extraction.review_status == "corrected":
        return extraction.corrected_value
    return extraction.normalized_value


# ---------------------------------------------------------------- candidates


def case_mentions(session: Session, case: InvestigationCase) -> list[DocumentExtraction]:
    """Supplier names and part numbers in the case's documents (usable ones only)."""
    query = (
        select(DocumentExtraction)
        .join(Document)
        .where(
            Document.case_id == case.id,
            DocumentExtraction.field_name.in_(SUPPLIER_FIELDS + PRODUCT_FIELDS),
        )
        .options(selectinload(DocumentExtraction.document))
        .order_by(Document.file_name, DocumentExtraction.page_number, DocumentExtraction.span_start)
    )
    return [e for e in session.scalars(query) if effective_value(e)]


def _supplier_names(session: Session, workspace_id: uuid.UUID) -> dict[uuid.UUID, list]:
    suppliers = session.scalars(
        select(Supplier)
        .where(Supplier.workspace_id == workspace_id)
        .options(selectinload(Supplier.aliases))
    )
    return {
        s.id: [(s.normalized_name, "legal name")]
        + [(a.normalized_alias, f"alias '{a.alias}'") for a in s.aliases]
        for s in suppliers
    }


def _product_identifiers(session: Session, workspace_id: uuid.UUID) -> dict[uuid.UUID, list]:
    products = session.scalars(
        select(Product)
        .where(Product.workspace_id == workspace_id)
        .options(selectinload(Product.identifiers))
    )
    return {p.id: [(i.scheme, i.value) for i in p.identifiers] for p in products}


def propose(mention: str, entities: dict[uuid.UUID, list], scorer) -> list[Proposal]:
    scored = []
    for entity_id, keys in entities.items():
        result = scorer(mention, keys)
        if result:
            method, score, features = result
            scored.append(Proposal(entity_id, method, score, {"mention": mention, **features}))
    scored.sort(key=lambda p: p.score, reverse=True)
    return scored[:MAX_CANDIDATES_PER_MENTION]


def generate_candidates(session: Session, case: InvestigationCase) -> int:
    """Add candidates for every mention in the case. Existing ones (and decisions) are kept.

    Returns how many new candidates were added. Caller commits.
    """
    existing = {
        (c.extraction_id, c.supplier_id or c.product_id)
        for c in session.scalars(
            select(EntityMatchCandidate).where(EntityMatchCandidate.case_id == case.id)
        )
    }
    suppliers = _supplier_names(session, case.workspace_id)
    products = _product_identifiers(session, case.workspace_id)
    added = 0
    now = datetime.now(UTC)
    for extraction in case_mentions(session, case):
        mention = effective_value(extraction)
        assert mention is not None
        is_supplier = extraction.field_name in SUPPLIER_FIELDS
        proposals = propose(
            mention,
            suppliers if is_supplier else products,
            score_supplier if is_supplier else score_product,
        )
        for p in proposals:
            if (extraction.id, p.entity_id) in existing:
                continue
            automatic = p.method == "exact_id"
            session.add(
                EntityMatchCandidate(
                    workspace_id=case.workspace_id,
                    case_id=case.id,
                    extraction_id=extraction.id,
                    entity_type="supplier" if is_supplier else "product",
                    supplier_id=p.entity_id if is_supplier else None,
                    product_id=None if is_supplier else p.entity_id,
                    method=p.method,
                    score=p.score,
                    features=p.features,
                    status="confirmed" if automatic else "pending",
                    decided_by=SYSTEM_ACTOR if automatic else None,
                    decided_at=now if automatic else None,
                    note="Exact identifier match (automatic)." if automatic else None,
                )
            )
            added += 1
    session.flush()
    return added


# ---------------------------------------------------------------- decisions


def get_candidate(
    session: Session, workspace_id: uuid.UUID, candidate_id: uuid.UUID
) -> EntityMatchCandidate | None:
    candidate = session.get(EntityMatchCandidate, candidate_id)
    if candidate is None or candidate.workspace_id != workspace_id:
        return None
    return candidate


def _state(c: EntityMatchCandidate) -> dict[str, str | None]:
    return {"status": c.status, "decided_by": c.decided_by, "note": c.note}


def decide(
    session: Session,
    candidate: EntityMatchCandidate,
    decision: MatchDecision,
    actor: str,
    note: str | None = None,
) -> EntityMatchCandidate:
    """Confirm or reject one candidate. Confirming one rejects the mention's other pending ones."""
    now = datetime.now(UTC)
    changed = [(candidate, _state(candidate))]
    candidate.status = "confirmed" if decision == "confirm" else "rejected"
    candidate.decided_by, candidate.decided_at, candidate.note = actor, now, note or None
    if decision == "confirm":
        siblings = session.scalars(
            select(EntityMatchCandidate).where(
                EntityMatchCandidate.extraction_id == candidate.extraction_id,
                EntityMatchCandidate.case_id == candidate.case_id,
                EntityMatchCandidate.id != candidate.id,
                EntityMatchCandidate.status == "pending",
            )
        )
        for other in siblings:
            changed.append((other, _state(other)))
            other.status, other.decided_by, other.decided_at = "rejected", actor, now
            other.note = "Another candidate was confirmed for this mention."
    for c, before in changed:
        action = "match.confirm" if c.status == "confirmed" else "match.reject"
        session.add(
            AuditLog(
                workspace_id=c.workspace_id,
                actor=actor,
                action=action,
                entity_type="entity_match_candidate",
                entity_id=c.id,
                before=before,
                after=_state(c),
            )
        )
    session.add(
        CaseEvent(
            case_id=candidate.case_id,
            type=f"match.{decision}",
            payload={"candidate_id": str(candidate.id), "actor": actor},
        )
    )
    session.commit()
    return candidate
