"""Rules R001-R011 (docs/03-prd.md §7, decisions D-025..D-027, D-045, D-049).

Each rule reads CaseFacts and returns findings. A finding never says what the origin
*is*: it says what looks wrong or missing, shows the evidence, and suggests an action.
Explanations are fixed templates filled with values, never LLM text. Each text is a
Msg (key + values, app/i18n/messages.py), so it can be shown in English or Spanish.

Which statements count as what:
- "Document declared origins" are declared_origin claims from documents. Rules about
  what parties declared (R001, R002, R008) use only these.
- The origin recorded in the customer's own product data is a master-data
  declared_origin claim. R003 checks whether it is just the supplier's HQ country;
  R010 checks whether any document backs it up.
- Kinds of origin (D-048): preferential and non-preferential statements answer
  different questions, so R002 compares statements only within one group
  (rules.base.origin_groups). R003, R008 and R010 work with countries "made in", so
  they read only non-preferential statements and those that do not say their kind.
"""

from datetime import date
from decimal import Decimal
from typing import Any

from app.i18n import Msg
from app.rules.base import (
    NON_PREFERENTIAL_GROUP,
    CaseFacts,
    ClaimFact,
    DocFact,
    EvidenceRef,
    FieldFact,
    Finding,
    Place,
    Rule,
    origin_groups,
)

ORIGIN_DOC_TYPES = ("origin_declaration", "origin_certificate")
# Fields some rule reads; R009 watches their confidence.
RULE_FIELDS = (
    "declared_origin",
    "ship_from_country",
    "manufacturing_country",
    "manufacturer_name",
    "part_number",
    "document_date",
    "valid_from",
    "valid_to",
    "bom_line",
)


def _claim_ref(c: ClaimFact, verb: str) -> EvidenceRef:
    """Evidence note for a claim; verb is a message key such as "declares_origin"."""
    shown = c.value_as_printed or c.value
    printed = Msg("ev.printed", shown=shown) if shown != c.value else ""
    if verb == "declares_origin" and c.origin_kind == "preferential":
        agreement = Msg("ev.under", agreement=c.agreement) if c.agreement else ""
        note = Msg(
            "ev.claim.declares_pref_origin",
            who=c.asserted_by,
            value=c.value,
            printed=printed,
            agreement=agreement,
        )
        return EvidenceRef(c.place, note)
    return EvidenceRef(
        c.place, Msg(f"ev.claim.{verb}", who=c.asserted_by, value=c.value, printed=printed)
    )


def _plain_origins(facts: CaseFacts, source_kind: str | None = None) -> list[ClaimFact]:
    """Declared origins that are not preferential (non-preferential or kind not stated)."""
    declared = facts.claims_of("declared_origin", source_kind)
    return [c for c in declared if c.origin_kind != "preferential"]


def _values(claims: list[ClaimFact]) -> list[str]:
    return sorted({c.value for c in claims})


def _months_between(earlier: date, later: date) -> int:
    months = (later.year - earlier.year) * 12 + later.month - earlier.month
    return months - (1 if later.day < earlier.day else 0)


# ---------------------------------------------------------------- R001


def r001_missing_declaration(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    if facts.claims_of("declared_origin", "document"):
        return []
    checked = [EvidenceRef(_doc_place(d), Msg("ev.no_origin_statement")) for d in facts.documents]
    if not checked and facts.product_place:
        checked = [EvidenceRef(facts.product_place, Msg("ev.no_documents"))]
    if not checked:
        return []  # nothing to point at: the case has no product and no documents
    return [
        Finding(
            key="case",
            title=Msg("r001.title"),
            explanation=Msg("r001.explanation", count=len(facts.documents)),
            evidence=checked,
            inputs={"documents_checked": [d.file_name for d in facts.documents]},
        )
    ]


def _doc_place(d: DocFact) -> Place:
    return Place(label=d.file_name, document_id=d.id)


# ---------------------------------------------------------------- R002


def r002_conflicting_origins(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    """Documents disagree on the origin, comparing only statements of the same kind.

    One finding per group (rules.base.origin_groups). The non-preferential group keeps
    the key "case", as before kinds existed; a preferential group's key names its
    agreement, so a conflict under one agreement is not mixed with another.
    """
    findings = []
    groups = origin_groups(facts.claims_of("declared_origin", "document"))
    for group, declared in groups.items():
        values = _values(declared)
        if len(values) < 2:
            continue
        plain = group == NON_PREFERENTIAL_GROUP
        agreement = next((c.agreement for c in declared if c.agreement), None)
        inputs: dict[str, Any] = {"declared_origins": values}
        counts = {"statements": len(declared), "count": len(values), "values": values}
        if plain:
            explanation = Msg("r002.explanation", **counts)
        else:
            inputs |= {"origin_kind": "preferential", "agreement": agreement}
            named = agreement or Msg("r002.no_agreement")
            explanation = Msg("r002.explanation_preferential", agreement=named, **counts)
        findings.append(
            Finding(
                key="case" if plain else f"pref:{group.removeprefix('preferential:')}",
                title=Msg("r002.title", values=values),
                explanation=explanation,
                evidence=[_claim_ref(c, "declares_origin") for c in declared],
                inputs=inputs,
            )
        )
    return findings


# ---------------------------------------------------------------- R003


def _origin_copied_from_hq(facts: CaseFacts) -> tuple[ClaimFact, ClaimFact] | None:
    """(recorded origin, HQ claim) when R003 fires, else None. R010 uses it too."""
    recorded = _plain_origins(facts, "master_data")
    hq = facts.claims_of("hq_country", "master_data")
    if not recorded or not hq:
        return None
    origin, hq_claim = recorded[0], hq[0]
    if origin.value != hq_claim.value:
        return None
    made_there = [c for c in facts.claims_of("manufacturing_country") if c.value == origin.value]
    if made_there:
        return None  # a manufacturing site in that country supports the recorded origin
    return origin, hq_claim


def r003_origin_from_hq(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    copied = _origin_copied_from_hq(facts)
    if copied is None:
        return []
    origin, hq_claim = copied
    others = [c for c in _plain_origins(facts, "document") if c.value != origin.value]
    evidence = [
        _claim_ref(origin, "records_origin"),
        _claim_ref(hq_claim, "records_hq"),
        *[_claim_ref(c, "declares_origin") for c in others],
    ]
    other_text = Msg("r003.others", values=_values(others)) if others else ""
    return [
        Finding(
            key="case",
            title=Msg("r003.title", origin=origin.value),
            explanation=Msg("r003.explanation", origin=origin.value, others=other_text),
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
        Msg("r004.reason.many", count=len(values))
        if len(values) > 1
        else Msg("r004.reason.supplier")
    )
    return [
        Finding(
            key="case",
            title=Msg("r004.title"),
            explanation=Msg("r004.explanation", reason=reason),
            evidence=[_claim_ref(c, "names_manufacturer") for c in named],
            inputs={"manufacturers": values, "supplier_role": facts.supplier_role},
        )
    ]


# ---------------------------------------------------------------- R005


MATCH_WORDS = {  # match decision -> message key
    "confirmed": "r005.match.confirmed",
    "pending": "r005.match.pending",
    "rejected": "r005.match.rejected",
    None: "r005.match.none",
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
            evidence = [EvidenceRef(f.place, Msg("ev.part_number", part=f.raw_value))]
            if facts.product_place:
                evidence.append(
                    EvidenceRef(
                        facts.product_place, Msg("ev.product_record", sku=facts.product_sku)
                    )
                )
            findings.append(
                Finding(
                    key=f"ext:{f.extraction_id}",
                    title=Msg("r005.title", part=f.raw_value, sku=facts.product_sku),
                    explanation=Msg(
                        "r005.explanation",
                        file=doc.file_name,
                        part=f.raw_value,
                        sku=facts.product_sku,
                        match=Msg(MATCH_WORDS.get(decision, MATCH_WORDS[None])),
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


# Origin documents can be judged on two dates (D-051):
# - the invoice dates in the case, standing in for the import date: was the shipment
#   covered by a declaration's validity period? This is what an audit asks.
# - the case check date: is the document still current for the next shipments?
# A document that prints an end date is judged by it; the age limit is only for
# documents without one, and it differs per type (a long-term supplier's declaration
# may run longer than a one-off certificate).


def max_age_for(doc: DocFact, params: dict[str, Any]) -> int:
    """The age limit (months) for an origin document without an end date."""
    if doc.doc_type == "origin_declaration":
        return int(params["max_age_months_declaration"])
    return int(params["max_age_months"])


def _date(f: FieldFact | None) -> date | None:
    return date.fromisoformat(f.value) if f and f.value else None


def invoice_dates(facts: CaseFacts) -> list[tuple[date, DocFact, FieldFact]]:
    """(date, invoice, field) for every invoice in the case with a usable date."""
    out = []
    for doc in facts.documents:
        issued = doc.first("document_date") if doc.doc_type == "invoice" else None
        if issued:
            out.append((date.fromisoformat(issued.value), doc, issued))
    return sorted(out, key=lambda x: (x[0], x[1].file_name))


def has_period(doc: DocFact) -> bool:
    return bool(doc.first("valid_from") or doc.first("valid_to"))


def covers(doc: DocFact, day: date) -> bool:
    """True if the document's printed validity period includes the day.

    A period with only one end is open on the other side."""
    start, end = _date(doc.first("valid_from")), _date(doc.first("valid_to"))
    return (start is None or start <= day) and (end is None or day <= end)


def uncovered_invoices(doc: DocFact, facts: CaseFacts) -> list[tuple[date, DocFact, FieldFact]]:
    """Invoices outside this document's period that no other origin document covers.

    Only documents that print a period count: a certificate with no period says
    nothing about which shipments it covers. When an old and a renewed declaration
    are both in the case, the old one is not blamed for invoices the new one covers.
    """
    if doc.doc_type not in ORIGIN_DOC_TYPES or not has_period(doc):
        return []
    others = [
        d
        for d in facts.documents
        if d.id != doc.id and d.doc_type in ORIGIN_DOC_TYPES and has_period(d)
    ]
    return [
        inv
        for inv in invoice_dates(facts)
        if not covers(doc, inv[0]) and not any(covers(d, inv[0]) for d in others)
    ]


def freshness(doc: DocFact, facts: CaseFacts, params: dict[str, Any]) -> tuple[str, int | None]:
    """State of an origin document: not_covering / expired / stale / current / undated.

    Shared by R006 and the dashboard, so both always agree. Returns (state, age in months).
    """
    valid_to, issued = doc.first("valid_to"), doc.first("document_date")
    age = _months_between(date.fromisoformat(issued.value), facts.check_date) if issued else None
    if uncovered_invoices(doc, facts):
        return "not_covering", age
    if valid_to and date.fromisoformat(valid_to.value) < facts.check_date:
        return "expired", age
    if not valid_to and age is not None and age > max_age_for(doc, params):
        return "stale", age
    return ("current" if (issued or valid_to) else "undated"), age


def _period_text(doc: DocFact) -> tuple[str, str]:
    start, end = doc.first("valid_from"), doc.first("valid_to")
    return (start.value if start else "…"), (end.value if end else "…")


def _period_ref(f: FieldFact) -> EvidenceRef:
    if f.field_name == "valid_to":
        return EvidenceRef(f.place, Msg("ev.valid_until", valid_to=f.value))
    return EvidenceRef(f.place, Msg("ev.valid_from", valid_from=f.value))


def r006_expired_or_stale(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    findings = []
    for doc in facts.documents:
        if doc.doc_type not in ORIGIN_DOC_TYPES:
            continue
        valid_to, issued = doc.first("valid_to"), doc.first("document_date")
        state, age = freshness(doc, facts, params)
        if state == "not_covering":
            missed = uncovered_invoices(doc, facts)
            dates = [d.isoformat() for d, _, _ in missed]
            start, end = _period_text(doc)
            period_fields = [f for f in (doc.first("valid_from"), valid_to) if f]
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=Msg("r006.not_covering.title", file=doc.file_name, dates=dates),
                    explanation=Msg(
                        "r006.not_covering.explanation",
                        start=start,
                        end=end,
                        dates=dates,
                        invoices=[inv.file_name for _, inv, _ in missed],
                    ),
                    evidence=[
                        *[
                            EvidenceRef(f.place, Msg("ev.invoice_dated", issued=d.isoformat()))
                            for d, _, f in missed
                        ],
                        *[_period_ref(f) for f in period_fields],
                    ],
                    inputs={"valid_from": start, "valid_to": end, "invoice_dates": dates},
                    document_id=doc.id,
                )
            )
        elif state == "expired" and valid_to:
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=Msg("r006.expired.title", file=doc.file_name, valid_to=valid_to.value),
                    explanation=Msg(
                        "r006.expired.explanation",
                        valid_to=valid_to.value,
                        check_date=facts.check_date.isoformat(),
                    ),
                    evidence=[
                        EvidenceRef(valid_to.place, Msg("ev.valid_until", valid_to=valid_to.value))
                    ],
                    inputs={"valid_to": valid_to.value, "check_date": str(facts.check_date)},
                    document_id=doc.id,
                )
            )
        elif state == "stale" and issued:
            max_age = max_age_for(doc, params)
            findings.append(
                Finding(
                    key=f"doc:{doc.id}",
                    title=Msg("r006.stale.title", file=doc.file_name, age=age),
                    explanation=Msg(
                        "r006.stale.explanation", issued=issued.value, age=age, max_age=max_age
                    ),
                    evidence=[EvidenceRef(issued.place, Msg("ev.dated", issued=issued.value))],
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
                    title=Msg("r007.empty.title", file=doc.file_name),
                    explanation=Msg("r007.empty.explanation"),
                    evidence=[EvidenceRef(_doc_place(doc), Msg("ev.no_bom_lines"))],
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
                title=Msg("r007.title", file=doc.file_name, incomplete=len(gaps), lines=len(lines)),
                explanation=Msg("r007.explanation", incomplete=len(gaps), no_origin=no_origin),
                evidence=[
                    EvidenceRef(
                        f.place,
                        Msg(
                            "ev.bom_line_missing",
                            line=(f.details or {}).get("line"),
                            missing=[Msg(f"bom.no.{m}") for m in missing],
                        ),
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
    declared = _plain_origins(facts, "document")  # "EU" (preferential) is not a country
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
            title=Msg("r008.title", ship=_values(ship), origin=origin),
            explanation=Msg("r008.explanation", ship=_values(ship), origin=origin),
            evidence=[
                *[_claim_ref(c, "ships_from") for c in ship],
                *[_claim_ref(c, "declares_origin") for c in declared],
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
                    title=Msg("r009.title", raw=f.raw_value, field=Msg(f"field.{f.field_name}")),
                    explanation=Msg(
                        "r009.explanation",
                        raw=f.raw_value,
                        file=doc.file_name,
                        confidence=f.confidence,
                        threshold=threshold,
                    ),
                    evidence=[
                        EvidenceRef(
                            f.place, Msg("ev.read_as", value=f.value or Msg("ev.not_understood"))
                        )
                    ],
                    inputs={
                        "field": f.field_name,
                        "confidence": str(f.confidence),
                        "threshold": str(threshold),
                    },
                    document_id=doc.id,
                )
            )
    return findings


# ---------------------------------------------------------------- R010


def r010_records_unsupported(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    """The origin in the customer's product data is backed by no document.

    Fires when the product record has an origin, at least one document declares an
    origin, and no document declares the recorded one (preferential statements are left
    out: D-048). Stays quiet when R003 fires:
    R003 already says the recorded origin looks copied from the HQ and lists the
    documents that disagree, so a second flag would repeat the same problem.
    """
    recorded = _plain_origins(facts, "master_data")
    # Your product data holds the country "made in"; preferential statements answer
    # another question and neither back it up nor contradict it (D-048).
    declared = _plain_origins(facts, "document")
    if not recorded or not declared or _origin_copied_from_hq(facts):
        return []
    origin = recorded[0]
    values = _values(declared)
    if origin.value in values:
        return []  # at least one document backs up the recorded origin
    return [
        Finding(
            key="case",
            title=Msg("r010.title", origin=origin.value, values=values),
            explanation=Msg(
                "r010.explanation",
                origin=origin.value,
                statements=len(declared),
                values=values,
            ),
            evidence=[
                _claim_ref(origin, "records_origin"),
                *[_claim_ref(c, "declares_origin") for c in declared],
            ],
            inputs={"recorded_origin": origin.value, "document_declared_origins": values},
        )
    ]


# ---------------------------------------------------------------- R011


def r011_made_elsewhere(facts: CaseFacts, params: dict[str, Any]) -> list[Finding]:
    """A document names a manufacturing site, but the documents declare another origin.

    Often correct (the last substantial processing happens elsewhere, or the site only
    makes a part), so it never says which is right: it asks for an explanation (D-049).
    Uses only non-preferential / not-stated declarations (D-048). Stays quiet when the
    documents disagree among themselves (R002's job) or when any site is in the
    declared country (that site backs the declaration).
    """
    declared = _plain_origins(facts, "document")
    values = _values(declared)
    sites = facts.claims_of("manufacturing_country")
    if len(values) != 1 or not sites:
        return []
    origin = values[0]
    if origin in {c.value for c in sites}:
        return []
    site_values = _values(sites)
    return [
        Finding(
            key="case",
            title=Msg("r011.title", sites=site_values, origin=origin),
            explanation=Msg("r011.explanation", sites=site_values, origin=origin),
            evidence=[
                *[_claim_ref(c, "names_site") for c in sites],
                *[_claim_ref(c, "declares_origin") for c in declared],
            ],
            inputs={"manufacturing_countries": site_values, "declared_origin": origin},
        )
    ]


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
        "2",
        "Conflicting declared origins",
        "high",
        "data_consistency",
        "Two or more documents declare different origins for the product.",
        "Ask the supplier to explain the difference and check which document is current.",
        r002_conflicting_origins,
    ),
    Rule(
        "R003",
        "2",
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
        "2",
        "Expired or stale document",
        "medium",
        "document_freshness",
        "An origin declaration or certificate does not cover the invoice dates in the case, "
        "has expired on the check date, or (when it prints no end date) is older than the "
        "limit for its type.",
        "Request a declaration that covers the shipment dates.",
        r006_expired_or_stale,
        {"max_age_months": 12, "max_age_months_declaration": 24},
        frozenset({"check_date", "age_months"}),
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
        "2",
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
    Rule(
        "R010",
        "2",
        "Recorded origin not backed by any document",
        "high",
        "origin_conflict",
        "Your product data records an origin, the documents declare origins, and none of "
        "them declares the recorded one.",
        "Check which is right: correct your product data, or ask the supplier why its "
        "documents say otherwise.",
        r010_records_unsupported,
    ),
    Rule(
        "R011",
        "1",
        "Made in one country, declared as another",
        "medium",
        "origin_conflict",
        "A document names a manufacturing site in one country, while the documents "
        "declare origin in another, and no site is known in the declared country.",
        "Ask the supplier where the last substantial processing happens and keep the "
        "answer with the case; it can be correct, but it must be explained.",
        r011_made_elsewhere,
    ),
)

RULES_BY_ID = {r.rule_id: r for r in RULES}
