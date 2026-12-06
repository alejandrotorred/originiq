"""Rules R001-R009 (docs/03-prd.md §7, decisions D-025..D-027).

Each rule reads CaseFacts and returns findings. A finding never says what the origin
*is*: it says what looks wrong or missing, shows the evidence, and suggests an action.
Explanations are fixed templates filled with values, never LLM text.

Which statements count as what:
- "Document declared origins" are declared_origin claims from documents. Rules about
  what parties declared (R001, R002, R008) use only these.
- The origin recorded in the customer's own product data is a master-data
  declared_origin claim. R003 checks whether it is just the supplier's HQ country.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from app.rules.base import CaseFacts, ClaimFact, DocFact, EvidenceRef, Finding, Place, Rule

ORIGIN_DOC_TYPES = ("origin_declaration", "origin_certificate")
# Fields some rule reads; R009 watches their confidence.
RULE_FIELDS = (
    "declared_origin",
    "ship_from_country",
    "manufacturing_country",
    "manufacturer_name",
    "part_number",
    "document_date",
    "valid_to",
    "bom_line",
)


def _claim_ref(c: ClaimFact, verb: str) -> EvidenceRef:
    shown = c.value_as_printed or c.value
    printed = f" (printed “{shown}”)" if shown != c.value else ""
    return EvidenceRef(c.place, f"{c.asserted_by} {verb} {c.value}{printed}")


def _values(claims: list[ClaimFact]) -> list[str]:
    return sorted({c.value for c in claims})


def _months_between(earlier: date, later: date) -> int:
    months = (later.year - earlier.year) * 12 + later.month - earlier.month
    return months - (1 if later.day < earlier.day else 0)


# ---------------------------------------------------------------- R001


def r001_missing_declaration(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    if facts.claims_of("declared_origin", "document"):
        return []
    checked = [EvidenceRef(_doc_place(d), "no origin statement found") for d in facts.documents]
    if not checked and facts.product_place:
        checked = [EvidenceRef(facts.product_place, "no documents in the case")]
    if not checked:
        return []  # nothing to point at: the case has no product and no documents
    return [
        Finding(
            key="case",
            title="No document declares an origin",
            explanation=(
                f"None of the {len(facts.documents)} document(s) in this case states a "
                "country of origin for the product."
            ),
            evidence=checked,
            inputs={"documents_checked": [d.file_name for d in facts.documents]},
        )
    ]


def _doc_place(d: DocFact) -> Place:
    return Place(label=d.file_name, document_id=d.id)


# ---------------------------------------------------------------- R002


def r002_conflicting_origins(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    declared = facts.claims_of("declared_origin", "document")
    values = _values(declared)
    if len(values) < 2:
        return []
    return [
        Finding(
            key="case",
            title=f"Documents declare different origins: {', '.join(values)}",
            explanation=(
                f"{len(declared)} origin statements in the documents name "
                f"{len(values)} different countries ({', '.join(values)}). At most one can "
                "be right for the same product."
            ),
            evidence=[_claim_ref(c, "declares origin") for c in declared],
            inputs={"declared_origins": values},
        )
    ]


# ---------------------------------------------------------------- R003


def r003_origin_from_hq(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    recorded = facts.claims_of("declared_origin", "master_data")
    hq = facts.claims_of("hq_country", "master_data")
    if not recorded or not hq:
        return []
    origin, hq_claim = recorded[0], hq[0]
    if origin.value != hq_claim.value:
        return []
    made_there = [c for c in facts.claims_of("manufacturing_country") if c.value == origin.value]
    if made_there:
        return []  # a manufacturing site in that country supports the recorded origin
    others = [c for c in facts.claims_of("declared_origin", "document") if c.value != origin.value]
    evidence = [
        _claim_ref(origin, "records origin"),
        _claim_ref(hq_claim, "records the supplier's head office in"),
        *[_claim_ref(c, "declares origin") for c in others],
    ]
    other_text = f" The documents declare {', '.join(_values(others))} instead." if others else ""
    return [
        Finding(
            key="case",
            title=f"Recorded origin {origin.value} may just be the supplier's HQ country",
            explanation=(
                f"Your product record says origin {origin.value}, which is also the "
                f"supplier's head-office country, and no evidence shows manufacturing in "
                f"{origin.value}.{other_text} A head office is not where goods are made."
            ),
            evidence=evidence,
            inputs={
                "recorded_origin": origin.value,
                "hq_country": hq_claim.value,
                "manufacturing_countries": _values(facts.claims_of("manufacturing_country")),
                "document_declared_origins": _values(others),
            },
        )
    ]


# ---------------------------------------------------------------- R004


def r004_manufacturer_mismatch(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    named = facts.claims_of("manufacturer", "document")
    values = _values(named)
    differs_from_supplier = (
        facts.supplier_role == "manufacturer"
        and facts.supplier_names
        and any(v not in facts.supplier_names for v in values)
    )
    if len(values) < 2 and not differs_from_supplier:
        return []
    reason = (
        f"The documents name {len(values)} different manufacturers."
        if len(values) > 1
        else "The case supplier is recorded as the manufacturer, but a document names "
        "another company."
    )
    return [
        Finding(
            key="case",
            title="Documents disagree on who the manufacturer is",
            explanation=(
                f"{reason} One of them may be a trader or intermediary, not the "
                "company that makes the goods."
            ),
            evidence=[_claim_ref(c, "names manufacturer") for c in named],
            inputs={"manufacturers": values, "supplier_role": facts.supplier_role},
        )
    ]


# ---------------------------------------------------------------- R005


MATCH_WORDS = {
    "confirmed": "a person confirmed it refers to this product anyway",
    "pending": "a possible match is waiting for a decision",
    "rejected": "the possible match was rejected",
    None: "no possible match was found",
}


def r005_identifier_mismatch(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    if not facts.product_identifiers:
        return []
    findings = []
    for doc in facts.documents:
        for f in doc.fields:
            if f.field_name != "part_number" or f.value is None:
                continue
            if f.value in facts.product_identifiers:
                continue
            decision = facts.part_matches.get(f.extraction_id)
            evidence = [EvidenceRef(f.place, f"part number “{f.raw_value}”")]
            if facts.product_place:
                evidence.append(
                    EvidenceRef(facts.product_place, f"product {facts.product_sku} record")
                )
            findings.append(
                Finding(
                    key=f"ext:{f.extraction_id}",
                    title=f"Part number {f.raw_value} is not one of {facts.product_sku}'s",
                    explanation=(
                        f"{doc.file_name} refers to part “{f.raw_value}”, which matches none "
                        f"of the identifiers of product {facts.product_sku}; "
                        f"{MATCH_WORDS.get(decision, MATCH_WORDS[None])}. The document may be "
                        "about a different variant."
                    ),
                    evidence=evidence,
                    inputs={
                        "part_number": f.raw_value,
                        "product_identifiers": sorted(facts.product_identifiers),
                        "match_status": decision,
                    },
                    document_id=doc.id,
                )
            )
    return findings


# ---------------------------------------------------------------- R006


def freshness(doc: DocFact, check_date: date, max_age: int) -> tuple[str, int | None]:
    """State of an origin document on the check date: expired / stale / current / undated.

    Shared by R006 and the dashboard, so both always agree. Returns (state, age in months).
    """
    valid_to, issued = doc.first("valid_to"), doc.first("document_date")
    age = _months_between(date.fromisoformat(issued.value), check_date) if issued else None
    if valid_to and date.fromisoformat(valid_to.value) < check_date:
        return "expired", age
    if age is not None and age > max_age:
        return "stale", age
    return ("current" if (issued or valid_to) else "undated"), age


def r006_expired_or_stale(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    max_age = int(params["max_age_months"])
    findings = []
    for doc in facts.documents:
        if doc.doc_type not in ORIGIN_DOC_TYPES:
            continue
        valid_to, issued = doc.first("valid_to"), doc.first("document_date")
        state, age = freshness(doc, facts.check_date, max_age)
        if state == "expired" and valid_to:
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=f"{doc.file_name} expired on {valid_to.value}",
                    explanation=(
                        f"The document is valid until {valid_to.value}, before the case "
                        f"check date {facts.check_date.isoformat()}."
                    ),
                    evidence=[EvidenceRef(valid_to.place, f"valid until {valid_to.value}")],
                    inputs={"valid_to": valid_to.value, "check_date": str(facts.check_date)},
                    document_id=doc.id,
                )
            )
        elif state == "stale" and issued:
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=f"{doc.file_name} is {age} months old",
                    explanation=(
                        f"The document is dated {issued.value}, {age} months before the "
                        f"check date; documents older than {max_age} months count as "
                        "stale."
                    ),
                    evidence=[EvidenceRef(issued.place, f"dated {issued.value}")],
                    inputs={
                        "document_date": issued.value,
                        "age_months": age,
                        "max_age_months": max_age,
                        "check_date": str(facts.check_date),
                    },
                    document_id=doc.id,
                )
            )
    return findings


# ---------------------------------------------------------------- R007


def r007_incomplete_bom(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    findings = []
    for doc in facts.documents:
        if doc.doc_type != "bom":
            continue
        lines = [f for f in doc.fields if f.field_name == "bom_line" and f.value is not None]
        if not lines:
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=f"{doc.file_name} has no readable lines",
                    explanation="The bill of materials lists no component lines.",
                    evidence=[EvidenceRef(_doc_place(doc), "no BOM lines found")],
                    document_id=doc.id,
                )
            )
            continue
        gaps = [(f, (f.details or {}).get("missing") or []) for f in lines]
        gaps = [(f, missing) for f, missing in gaps if missing]
        if not gaps:
            continue
        no_origin = sum("origin" in missing for _, missing in gaps)
        findings.append(
            Finding(
                key=f"doc:{doc.id}",
                title=f"{doc.file_name}: {len(gaps)} of {len(lines)} lines incomplete",
                explanation=(
                    f"{len(gaps)} BOM line(s) leave something blank; {no_origin} without a "
                    "component origin. Without component origins the origin of the finished "
                    "product cannot be checked."
                ),
                evidence=[
                    EvidenceRef(
                        f.place,
                        f"line {(f.details or {}).get('line')}: no {', no '.join(missing)}",
                    )
                    for f, missing in gaps
                ],
                inputs={"lines": len(lines), "incomplete": len(gaps), "without_origin": no_origin},
                document_id=doc.id,
                severity="medium" if no_origin else "low",
            )
        )
    return findings


# ---------------------------------------------------------------- R008


def r008_ship_from_differs(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    declared = facts.claims_of("declared_origin", "document")
    values = _values(declared)
    if len(values) != 1 or facts.claims_of("manufacturing_country"):
        return []  # no declaration, conflicting ones (R002), or a manufacturing site is known
    origin = values[0]
    ship = [c for c in facts.claims_of("ship_from_country") if c.value != origin]
    if not ship:
        return []
    return [
        Finding(
            key="case",
            title=f"Ships from {', '.join(_values(ship))} but declared origin is {origin}",
            explanation=(
                f"The goods ship from {', '.join(_values(ship))}, while the documents "
                f"declare origin {origin}, and no document names a manufacturing site. "
                "This is normal for goods in transit or sold through a trader, but where "
                "the goods are made is not shown."
            ),
            evidence=[
                *[_claim_ref(c, "ships from") for c in ship],
                *[_claim_ref(c, "declares origin") for c in declared],
            ],
            inputs={"ship_from": _values(ship), "declared_origin": origin},
        )
    ]


# ---------------------------------------------------------------- R009


def r009_low_confidence(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    threshold = Decimal(str(params["min_confidence"]))
    findings = []
    for doc in facts.documents:
        for f in doc.fields:
            if f.field_name not in RULE_FIELDS or f.review_status != "pending":
                continue
            if f.confidence >= threshold:
                continue
            findings.append(
                Finding(
                    key=f"ext:{f.extraction_id}",
                    title=f"Check “{f.raw_value}” ({f.field_name.replace('_', ' ')})",
                    explanation=(
                        f"The value “{f.raw_value}” in {doc.file_name} was read with "
                        f"confidence {f.confidence} (below {threshold}) and nobody has "
                        "checked it yet. Rules that use it may be wrong until it is reviewed."
                    ),
                    evidence=[EvidenceRef(f.place, f"read as {f.value or 'not understood'}")],
                    inputs={
                        "field": f.field_name,
                        "confidence": str(f.confidence),
                        "threshold": str(threshold),
                    },
                    document_id=doc.id,
                )
            )
    return findings


# ---------------------------------------------------------------- registry

RULES: tuple[Rule, ...] = (
    Rule(
        "R001",
        "1",
        "Missing origin declaration",
        "high",
        "evidence_completeness",
        "No document in the case states a country of origin.",
        "Request a declaration or certificate of origin from the supplier.",
        r001_missing_declaration,
    ),
    Rule(
        "R002",
        "1",
        "Conflicting declared origins",
        "high",
        "data_consistency",
        "Two or more documents declare different origins for the product.",
        "Ask the supplier to explain the difference and check which document is current.",
        r002_conflicting_origins,
    ),
    Rule(
        "R003",
        "1",
        "Origin possibly inferred from supplier country",
        "medium",
        "origin_conflict",
        "The origin in your product data equals the supplier's HQ country and no "
        "manufacturing evidence supports it.",
        "Obtain manufacturing evidence; do not treat the HQ country as the origin.",
        r003_origin_from_hq,
    ),
    Rule(
        "R004",
        "1",
        "Manufacturer mismatch",
        "high",
        "data_consistency",
        "Documents name different manufacturers (after cleaning the names).",
        "Confirm which company manufactures the goods and which is an intermediary.",
        r004_manufacturer_mismatch,
    ),
    Rule(
        "R005",
        "1",
        "Product identifier mismatch",
        "medium",
        "data_consistency",
        "A part number on a document matches none of the case product's identifiers.",
        "Confirm the document refers to this product and not a variant.",
        r005_identifier_mismatch,
    ),
    Rule(
        "R006",
        "1",
        "Expired or stale document",
        "medium",
        "document_freshness",
        "An origin declaration or certificate has expired, or is older than the configured age.",
        "Request a current declaration.",
        r006_expired_or_stale,
        {"max_age_months": 12},
    ),
    Rule(
        "R007",
        "1",
        "Incomplete BOM",
        "low",
        "evidence_completeness",
        "Bill-of-materials lines miss component origin or quantity, or there are no lines.",
        "Request a completed BOM.",
        r007_incomplete_bom,
    ),
    Rule(
        "R008",
        "1",
        "Ship-from differs from declared origin, no manufacturing evidence",
        "info",
        "origin_conflict",
        "The ship-from country differs from the declared origin and no manufacturing "
        "site is known.",
        "Normal for transit; verify where the goods are manufactured.",
        r008_ship_from_differs,
    ),
    Rule(
        "R009",
        "1",
        "Unreviewed low-confidence extraction",
        "low",
        "evidence_completeness",
        "A field used by a rule was read with low confidence and nobody has checked it.",
        "Review the extracted value on the document screen.",
        r009_low_confidence,
        {"min_confidence": "0.80"},
    ),
)

RULES_BY_ID = {r.rule_id: r for r in RULES}
