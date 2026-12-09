"""Build origin claims and their evidence for one case (deterministic, safe to re-run).

A claim records *what a source says*, never what is true (D-003):
- From supplier master data: HQ country, operating country, ship-from country.
- From product master data: the origin country recorded in the customer's own system
  (a declared_origin claim by "Product master data"; it may be a copied HQ country).
- From the case's documents: declared origin, ship-from country, manufacturing-site
  country and manufacturer name, each pointing to the exact page and text span.

Evidence links each claim to its own source ("supports") and to the other claims of
the same type: same value = corroboration ("supports"), different value =
"contradicts". Whether a contradiction is a problem is decided by rules (Stage 5)
and by people, not here.

Each declared origin also carries its kind (D-048): non-preferential, preferential
(with the agreement the document names) or "not_stated". The kind comes only from
words printed on the document ("Preferential origin:", "Origin type:"), never from
its title; the origin in your product data is "not_stated". Only statements of the
same kind are linked as supporting or contradicting each other (rules.base.comparable).

Fields the system did not understand and nobody corrected are not turned into
claims; they are listed as "needs review" instead of being guessed.

In a document that lists several part numbers, an origin line counts only when it
sits under the case product's part number (D-052, app.services.product_scope);
lines about other products are set aside and listed, never turned into claims.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Document,
    DocumentExtraction,
    EntityMatchCandidate,
    EvidenceItem,
    InvestigationCase,
    OriginClaim,
    Product,
    SourceRecord,
    Supplier,
)
from app.rules.base import ClaimFact, Place, comparable
from app.services.matching import effective_value
from app.services.product_scope import DocumentScope, Line, document_scope

# Document field -> claim type.
FIELD_TO_CLAIM = {
    "declared_origin": "declared_origin",
    "ship_from_country": "ship_from_country",
    "manufacturing_country": "manufacturing_country",
    "manufacturer_name": "manufacturer",
}
# Supplier address type -> claim type (a "registered" address is the HQ, already covered).
ADDRESS_TO_CLAIM = {"operating": "operating_country", "ship_from": "ship_from_country"}
MASTER_DATA = "Supplier master data"
PRODUCT_MASTER_DATA = "Product master data"
CLAIM_LABELS = {
    "hq_country": "HQ country",
    "operating_country": "Operating country",
    "ship_from_country": "Ship-from country",
    "manufacturing_country": "Manufacturing site country",
    "declared_origin": "Declared origin",
    "manufacturer": "Manufacturer",
}


def statement_kind(extraction: DocumentExtraction) -> str:
    """Kind of origin a declared-origin field states (D-048).

    The line's own label wins ("Preferential origin: EU"); else the document's
    "Origin type" field, as reviewed (a rejected or unreadable one does not count);
    else "not_stated". Two different readable origin types on one document also give
    "not_stated": a person has to say which applies.
    """
    line_kind = (extraction.details or {}).get("origin_kind")
    if line_kind:
        return line_kind
    kinds = {
        effective_value(e)
        for e in extraction.document.extractions
        if e.field_name == "origin_kind" and effective_value(e)
    }
    return kinds.pop() if len(kinds) == 1 else "not_stated"


def document_agreement(document: Document) -> str | None:
    """The agreement a document names (as reviewed), or None."""
    return next(
        (
            effective_value(e)
            for e in document.extractions
            if e.field_name == "preference_agreement" and effective_value(e)
        ),
        None,
    )


def _as_fact(claim: OriginClaim) -> ClaimFact:
    """Just enough of a claim to ask rules.base.comparable."""
    return ClaimFact(
        claim_type=claim.claim_type,
        value=claim.value,
        source_kind=claim.source_kind,
        asserted_by=claim.asserted_by,
        place=Place(label=""),
        origin_kind=claim.origin_kind,
        agreement=claim.preference_agreement,
    )


@dataclass
class BuildSummary:
    claims: int = 0
    evidence: int = 0
    contradictions: int = 0
    set_aside: int = 0
    needs_review: list[dict] = field(default_factory=list)


def _lines(document: Document) -> list[Line]:
    return [
        Line(
            id=e.id,
            field_name=e.field_name,
            page=e.page_number,
            start=e.span_start,
            value=effective_value(e),
            raw=e.raw_value,
        )
        for e in document.extractions
    ]


def case_scopes(
    session: Session, case: InvestigationCase, documents: list[Document] | None = None
) -> dict[uuid.UUID, DocumentScope]:
    """Product scope of each of the case's documents (D-052), by document id."""
    if documents is None:
        documents = list(
            session.scalars(
                select(Document)
                .where(Document.case_id == case.id)
                .options(selectinload(Document.extractions))
            )
        )
    identifiers: frozenset[str] | None = None
    confirmed: frozenset = frozenset()
    if case.product_id:
        product = session.scalar(
            select(Product)
            .where(Product.id == case.product_id)
            .options(selectinload(Product.identifiers))
        )
        assert product is not None
        identifiers = frozenset(i.value for i in product.identifiers)
        confirmed = frozenset(
            session.scalars(
                select(EntityMatchCandidate.extraction_id).where(
                    EntityMatchCandidate.case_id == case.id,
                    EntityMatchCandidate.product_id == case.product_id,
                    EntityMatchCandidate.status == "confirmed",
                )
            )
        )
    return {d.id: document_scope(_lines(d), identifiers, confirmed) for d in documents}


@dataclass(frozen=True)
class SetAside:
    """An origin line left out because it is about another part number (D-052)."""

    extraction: DocumentExtraction
    part_number: str  # as printed


def set_aside_lines(session: Session, case: InvestigationCase) -> list[SetAside]:
    """Claim fields in the case's documents that are about another product."""
    documents = list(
        session.scalars(
            select(Document)
            .where(Document.case_id == case.id)
            .options(selectinload(Document.extractions))
            .order_by(Document.file_name)
        )
    )
    scopes = case_scopes(session, case, documents)
    out = []
    for document in documents:
        scope = scopes[document.id]
        for e in sorted(document.extractions, key=lambda e: (e.page_number, e.span_start)):
            if e.field_name in FIELD_TO_CLAIM and e.id in scope.set_aside:
                out.append(SetAside(e, scope.part_raw[scope.part_of[e.id]]))
    return out


def needs_review(session: Session, case: InvestigationCase) -> list[DocumentExtraction]:
    """Claim fields in the case's documents that have no usable value yet.

    Fields about another product (D-052) are not listed: nobody needs to review them.
    """
    query = (
        select(DocumentExtraction)
        .join(Document)
        .where(
            Document.case_id == case.id,
            DocumentExtraction.field_name.in_(FIELD_TO_CLAIM),
            DocumentExtraction.review_status != "rejected",
        )
        .options(selectinload(DocumentExtraction.document))
    )
    pending = [e for e in session.scalars(query) if effective_value(e) is None]
    if not pending:
        return pending
    set_aside: set = set()
    for scope in case_scopes(session, case).values():
        set_aside |= scope.set_aside
    return [e for e in pending if e.id not in set_aside]


def _document_source(session: Session, extraction: DocumentExtraction) -> SourceRecord:
    """One source_record per extracted field, reused when claims are rebuilt."""
    existing = session.scalar(
        select(SourceRecord).where(SourceRecord.extraction_id == extraction.id)
    )
    if existing:
        return existing
    document = extraction.document
    source = SourceRecord(
        workspace_id=document.workspace_id,
        kind="document_page",
        document_id=document.id,
        extraction_id=extraction.id,
        locator={
            "file": document.file_name,
            "page": extraction.page_number,
            "start": extraction.span_start,
            "end": extraction.span_end,
            "field": extraction.field_name,
        },
        raw={"text": extraction.raw_value},
    )
    session.add(source)
    session.flush()
    return source


def _document_facts(
    document: Document, confirmed_supplier: dict[uuid.UUID, uuid.UUID]
) -> tuple[str, uuid.UUID | None, date | None]:
    """Who issued a document (as printed), the matched supplier if confirmed, and its date.

    confirmed_supplier maps an extraction id to the supplier a person (or an exact
    identifier) confirmed for it.
    """
    issuer = next(
        (
            e
            for e in document.extractions
            if e.field_name == "supplier_name" and e.review_status != "rejected"
        ),
        None,
    )
    doc_date = next(
        (
            effective_value(e)
            for e in document.extractions
            if e.field_name == "document_date" and effective_value(e)
        ),
        None,
    )
    asserted_by = issuer.raw_value if issuer else document.file_name
    issuer_supplier = confirmed_supplier.get(issuer.id) if issuer else None
    return asserted_by, issuer_supplier, date.fromisoformat(doc_date) if doc_date else None


def build_claims(session: Session, case: InvestigationCase) -> BuildSummary:
    """Delete this case's claims and build them again from current data. Caller commits.

    Re-building is safe in Stage 4 because nothing reviews claims yet; once claims can
    be reviewed (Stage 5), reviewed claims must be kept.
    """
    session.execute(delete(OriginClaim).where(OriginClaim.case_id == case.id))
    summary = BuildSummary()
    claims: list[OriginClaim] = []

    def add(claim_type: str, value: str, source: SourceRecord, **extra) -> None:
        claim = OriginClaim(
            workspace_id=case.workspace_id,
            case_id=case.id,
            supplier_id=case.supplier_id,
            product_id=case.product_id,
            claim_type=claim_type,
            value=value,
            source_record_id=source.id,
            status="unreviewed",
            **extra,
        )
        claim.source_record = source
        claims.append(claim)

    # 1. Supplier master data.
    if case.supplier_id:
        supplier = session.scalar(
            select(Supplier)
            .where(Supplier.id == case.supplier_id)
            .options(selectinload(Supplier.addresses), selectinload(Supplier.source_record))
        )
        assert supplier is not None
        common = {
            "asserted_by": MASTER_DATA,
            "asserted_by_supplier_id": supplier.id,
            "source_kind": "master_data",
        }
        if supplier.hq_country:
            add("hq_country", supplier.hq_country, supplier.source_record, **common)
        for address in supplier.addresses:
            claim_type = ADDRESS_TO_CLAIM.get(address.type)
            if claim_type:
                source = session.get(SourceRecord, address.source_record_id)
                assert source is not None
                add(claim_type, address.country, source, **common)

    if case.product_id:
        product = session.scalar(
            select(Product)
            .where(Product.id == case.product_id)
            .options(selectinload(Product.source_record))
        )
        assert product is not None
        if product.origin_country_recorded:
            add(
                "declared_origin",
                product.origin_country_recorded,
                product.source_record,
                asserted_by=PRODUCT_MASTER_DATA,
                source_kind="master_data",
                origin_kind="not_stated",
            )

    # 2. The case's documents.
    documents = session.scalars(
        select(Document)
        .where(Document.case_id == case.id)
        .options(selectinload(Document.extractions))
        .order_by(Document.file_name)
    ).all()
    confirmed_supplier = {
        m.extraction_id: m.supplier_id
        for m in session.scalars(
            select(EntityMatchCandidate).where(
                EntityMatchCandidate.case_id == case.id,
                EntityMatchCandidate.status == "confirmed",
                EntityMatchCandidate.entity_type == "supplier",
            )
        )
        if m.supplier_id
    }
    scopes = case_scopes(session, case, list(documents))
    for document in documents:
        asserted_by, issuer_supplier, asserted_on = _document_facts(document, confirmed_supplier)
        agreement = document_agreement(document)
        set_aside = scopes[document.id].set_aside
        for e in document.extractions:
            claim_type = FIELD_TO_CLAIM.get(e.field_name)
            value = effective_value(e)
            if claim_type is None or value is None:
                continue
            if e.id in set_aside:
                summary.set_aside += 1  # about another part number (D-052)
                continue
            kind: dict = {}
            if claim_type == "declared_origin":
                origin_kind = statement_kind(e)
                kind = {
                    "origin_kind": origin_kind,
                    "preference_agreement": agreement if origin_kind == "preferential" else None,
                }
            add(
                claim_type,
                value,
                _document_source(session, e),
                value_as_printed=e.raw_value,
                asserted_by=asserted_by,
                asserted_by_supplier_id=issuer_supplier,
                asserted_on=asserted_on,
                source_kind="document",
                document_id=document.id,
                extraction_id=e.id,
                **kind,
            )

    session.add_all(claims)
    session.flush()

    # 3. Evidence: each claim's own source, then agreement/disagreement with others.
    # Declared origins of different kinds answer different questions: not linked.
    facts = {id(c): _as_fact(c) for c in claims}
    for claim in claims:
        label = CLAIM_LABELS[claim.claim_type]
        claim.evidence.append(
            EvidenceItem(
                source_record_id=claim.source_record_id,
                relation="supports",
                excerpt=f"{label}: {claim.value_as_printed or claim.value}",
                created_by="system",
            )
        )
        for other in claims:
            if other is claim or other.claim_type != claim.claim_type:
                continue
            if claim.claim_type == "declared_origin" and not comparable(
                facts[id(claim)], facts[id(other)]
            ):
                continue
            same = other.value == claim.value
            summary.contradictions += 0 if same else 1
            claim.evidence.append(
                EvidenceItem(
                    source_record_id=other.source_record_id,
                    related_claim_id=other.id,
                    relation="supports" if same else "contradicts",
                    excerpt=f"{other.asserted_by}: {label} {other.value_as_printed or other.value}",
                    created_by="system",
                )
            )
    session.flush()
    summary.claims = len(claims)
    summary.evidence = sum(len(c.evidence) for c in claims)
    summary.contradictions //= 2  # each disagreeing pair was counted from both sides
    summary.needs_review = [
        {
            "extraction_id": str(e.id),
            "document": e.document.file_name,
            "field": e.field_name,
            "raw_value": e.raw_value,
        }
        for e in needs_review(session, case)
    ]
    return summary
