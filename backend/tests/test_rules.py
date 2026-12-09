"""Unit tests for rules R001-R011 with small hand-made facts (no database)."""

from datetime import date
from decimal import Decimal

from app.rules.base import CaseFacts, ClaimFact, DocFact, FieldFact, Place
from app.rules.definitions import RULES, RULES_BY_ID

CHECK = date(2026, 12, 1)
DOC_PLACE = Place("doc.pdf · page 1", document_id="d1", page=1)
ROW_PLACE = Place("suppliers.csv · row 2", source_record_id="s1")


def claim(claim_type, value, kind="document", by="Supplier X", place=DOC_PLACE):
    return ClaimFact(claim_type, value, kind, by, place)


def field_(name, value, raw=None, confidence="0.95", status="pending", details=None, ext="e1"):
    return FieldFact(
        extraction_id=ext,
        field_name=name,
        raw_value=raw or value or "?",
        value=value,
        confidence=Decimal(confidence),
        review_status=status,
        place=DOC_PLACE,
        details=details,
    )


def doc(doc_type, *fields, name="doc.pdf", id_="d1"):
    return DocFact(id=id_, file_name=name, doc_type=doc_type, fields=tuple(fields))


def run(rule_id, facts):
    rule = RULES_BY_ID[rule_id]
    return rule.check(facts, dict(rule.default_params))


def test_every_rule_has_id_version_and_action():
    assert [r.rule_id for r in RULES] == [f"R{i:03d}" for i in range(1, 12)]
    for r in RULES:
        assert r.version and r.suggested_action and r.description
        assert r.severity in ("info", "low", "medium", "high")


# R001


def test_r001_fires_when_no_document_declares_origin():
    facts = CaseFacts(
        CHECK, documents=(doc("invoice"),), claims=(claim("hq_country", "IE", "master_data"),)
    )
    (finding,) = run("R001", facts)
    assert finding.evidence[0].place.document_id == "d1"


def test_r001_ignores_master_data_origin():
    facts = CaseFacts(
        CHECK,
        documents=(doc("invoice"),),
        claims=(claim("declared_origin", "IE", "master_data", place=ROW_PLACE),),
    )
    assert len(run("R001", facts)) == 1
    facts = CaseFacts(CHECK, documents=(doc("invoice"),), claims=(claim("declared_origin", "DE"),))
    assert run("R001", facts) == []


# R002


def test_r002_needs_two_different_document_origins():
    same = CaseFacts(CHECK, claims=(claim("declared_origin", "DE"), claim("declared_origin", "DE")))
    assert run("R002", same) == []
    different = CaseFacts(
        CHECK, claims=(claim("declared_origin", "DE"), claim("declared_origin", "CN"))
    )
    (finding,) = run("R002", different)
    assert finding.inputs == {"declared_origins": ["CN", "DE"]}
    assert len(finding.evidence) == 2


def test_r002_does_not_count_your_own_records():
    facts = CaseFacts(
        CHECK,
        claims=(claim("declared_origin", "DE"), claim("declared_origin", "IE", "master_data")),
    )
    assert run("R002", facts) == []


# R003


def test_r003_recorded_origin_equal_to_hq_without_manufacturing_evidence():
    base = (
        claim("declared_origin", "IE", "master_data", by="Product master data", place=ROW_PLACE),
        claim("hq_country", "IE", "master_data", place=ROW_PLACE),
    )
    (finding,) = run("R003", CaseFacts(CHECK, claims=base))
    assert finding.inputs["recorded_origin"] == "IE"
    # A manufacturing site in that country supports the recorded origin: no flag.
    supported = CaseFacts(CHECK, claims=(*base, claim("manufacturing_country", "IE")))
    assert run("R003", supported) == []


def test_r003_silent_when_recorded_origin_differs_from_hq():
    facts = CaseFacts(
        CHECK,
        claims=(
            claim("declared_origin", "VN", "master_data", place=ROW_PLACE),
            claim("hq_country", "IE", "master_data", place=ROW_PLACE),
        ),
    )
    assert run("R003", facts) == []


# R004


def test_r004_two_manufacturer_names():
    facts = CaseFacts(
        CHECK, claims=(claim("manufacturer", "velmora"), claim("manufacturer", "tessaline"))
    )
    assert len(run("R004", facts)) == 1


def test_r004_manufacturer_supplier_named_differently():
    facts = CaseFacts(
        CHECK,
        supplier_role="manufacturer",
        supplier_names=frozenset({"quorvane components"}),
        claims=(claim("manufacturer", "other works"),),
    )
    assert len(run("R004", facts)) == 1
    trader = CaseFacts(
        CHECK,
        supplier_role="trader",
        supplier_names=frozenset({"tessaline trading"}),
        claims=(claim("manufacturer", "velmora"),),
    )
    assert run("R004", trader) == []


# R005


def test_r005_part_number_not_in_product_identifiers():
    facts = CaseFacts(
        CHECK,
        product_sku="PRD-3001",
        product_identifiers=frozenset({"PRD3001", "TVPS4810"}),
        documents=(
            doc("invoice", field_("part_number", "TVPS4810", raw="TV-PS4810", ext="ok")),
            doc(
                "origin_declaration",
                field_("part_number", "TVPS4810B", raw="TV-PS4810-B", ext="x"),
                id_="d2",
            ),
        ),
        part_matches={"x": "confirmed"},
    )
    (finding,) = run("R005", facts)
    assert finding.key == "ext:x" and finding.document_id == "d2"
    assert "confirmed" in str(finding.explanation)  # a confirmed match does not hide the difference


# R006


def test_r006_expired_and_stale():
    expired = doc(
        "origin_declaration",
        field_("valid_to", "2025-05-09"),
        field_("document_date", "2024-05-10"),
    )
    (finding,) = run("R006", CaseFacts(CHECK, documents=(expired,)))
    assert "expired" in str(finding.title)
    stale = doc("origin_certificate", field_("document_date", "2025-10-01"))
    (finding,) = run("R006", CaseFacts(CHECK, documents=(stale,)))
    assert finding.inputs["age_months"] == 14
    fresh = doc("origin_certificate", field_("document_date", "2026-01-15"))
    assert run("R006", CaseFacts(CHECK, documents=(fresh,))) == []


def test_r006_threshold_comes_from_params():
    stale = doc("origin_certificate", field_("document_date", "2026-01-15"))
    rule = RULES_BY_ID["R006"]
    assert rule.check(CaseFacts(CHECK, documents=(stale,)), {"max_age_months": 6})


def test_r006_ignores_invoices():
    old_invoice = doc("invoice", field_("document_date", "2020-01-01"))
    assert run("R006", CaseFacts(CHECK, documents=(old_invoice,))) == []


# R006 v2 (D-051): validity against the invoice dates; age limit per type, only
# for documents that print no end date.


def declaration(start, end, issued=None, id_="decl", name="decl.pdf"):
    fields = [field_("document_date", issued or start, ext=f"{id_}-date")]
    if start:
        fields.append(field_("valid_from", start, ext=f"{id_}-from"))
    if end:
        fields.append(field_("valid_to", end, ext=f"{id_}-to"))
    return doc("origin_declaration", *fields, name=name, id_=id_)


def invoice(day, id_="inv", name="invoice.pdf"):
    return doc("invoice", field_("document_date", day, ext=f"{id_}-date"), name=name, id_=id_)


def test_r006_invoice_inside_the_period_is_covered():
    facts = CaseFacts(
        CHECK, documents=(declaration("2026-07-01", "2027-06-30"), invoice("2026-10-14"))
    )
    assert run("R006", facts) == []


def test_r006_invoice_outside_the_period_is_named():
    facts = CaseFacts(
        CHECK, documents=(declaration("2024-05-10", "2025-05-09"), invoice("2026-11-02"))
    )
    (finding,) = run("R006", facts)
    assert str(finding.title) == "decl.pdf does not cover the invoice of 2026-11-02"
    assert finding.inputs == {
        "valid_from": "2024-05-10",
        "valid_to": "2025-05-09",
        "invoice_dates": ["2026-11-02"],
    }
    # The invoice first, then the period it falls outside.
    assert [str(e.note) for e in finding.evidence] == [
        "invoice dated 2026-11-02",
        "valid from 2024-05-10",
        "valid until 2025-05-09",
    ]


def test_r006_invoice_before_the_period_starts_is_not_covered():
    facts = CaseFacts(
        CHECK, documents=(declaration("2026-09-01", "2027-08-31"), invoice("2026-08-15"))
    )
    (finding,) = run("R006", facts)
    assert finding.inputs["invoice_dates"] == ["2026-08-15"]


def test_r006_a_renewed_declaration_covers_for_the_old_one():
    old = declaration("2024-05-10", "2025-05-09", id_="old", name="old.pdf")
    new = declaration("2026-01-01", "2026-12-31", id_="new", name="new.pdf")
    facts = CaseFacts(CHECK, documents=(old, new, invoice("2026-11-02")))
    # The invoice is covered by the new one; the old one is only expired on the check date.
    (finding,) = run("R006", facts)
    assert finding.document_id == "old" and "expired" in str(finding.title)


def test_r006_only_invoices_outside_every_period_count():
    facts = CaseFacts(
        CHECK,
        documents=(
            declaration("2026-01-01", "2026-06-30"),
            invoice("2026-03-01", id_="i1", name="march.pdf"),
            invoice("2026-09-01", id_="i2", name="september.pdf"),
        ),
    )
    (finding,) = run("R006", facts)
    assert finding.inputs["invoice_dates"] == ["2026-09-01"]
    assert "september.pdf" in str(finding.explanation)


def test_r006_a_certificate_without_a_period_says_nothing_about_coverage():
    cert = doc("origin_certificate", field_("document_date", "2026-09-15"), id_="cert")
    facts = CaseFacts(CHECK, documents=(cert, invoice("2026-11-02")))
    assert run("R006", facts) == []


def test_r006_a_running_declaration_is_never_stale_by_age():
    """A 24-month declaration issued 20 months ago is fine until its end date (the bug the
    review found: v1 called it stale after 12 months)."""
    facts = CaseFacts(CHECK, documents=(declaration("2025-04-01", "2027-03-31"),))
    assert run("R006", facts) == []


def test_r006_age_limit_per_type_when_no_end_date_is_printed():
    decl_18 = declaration(None, None, issued="2025-06-01")
    cert_18 = doc("origin_certificate", field_("document_date", "2025-06-01"))
    assert run("R006", CaseFacts(CHECK, documents=(decl_18,))) == []  # limit 24
    (finding,) = run("R006", CaseFacts(CHECK, documents=(cert_18,)))  # limit 12
    assert finding.inputs["max_age_months"] == 12
    decl_30 = declaration(None, None, issued="2024-06-01")
    (finding,) = run("R006", CaseFacts(CHECK, documents=(decl_30,)))
    assert finding.inputs["max_age_months"] == 24 and finding.inputs["age_months"] == 30


def test_r006_without_invoices_falls_back_to_the_check_date():
    facts = CaseFacts(CHECK, documents=(declaration("2024-05-10", "2025-05-09"),))
    (finding,) = run("R006", facts)
    assert "expired" in str(finding.title)


# R007


def bom_line(line, missing):
    return field_(
        "bom_line", f"line {line}", details={"line": line, "missing": missing}, ext=f"b{line}"
    )


def test_r007_missing_origin_is_medium_quantity_only_is_low():
    bom = doc("bom", bom_line(1, []), bom_line(2, ["origin"]), bom_line(3, ["quantity"]))
    (finding,) = run("R007", CaseFacts(CHECK, documents=(bom,)))
    assert finding.severity == "medium" and len(finding.evidence) == 2
    only_qty = doc("bom", bom_line(1, ["quantity"]))
    (finding,) = run("R007", CaseFacts(CHECK, documents=(only_qty,)))
    assert finding.severity == "low"


def test_r007_empty_bom_and_complete_bom():
    assert len(run("R007", CaseFacts(CHECK, documents=(doc("bom"),)))) == 1
    assert run("R007", CaseFacts(CHECK, documents=(doc("bom", bom_line(1, [])),))) == []


# R008


def test_r008_ship_from_differs_without_manufacturing_site():
    claims = (claim("declared_origin", "VN"), claim("ship_from_country", "NL"))
    (finding,) = run("R008", CaseFacts(CHECK, claims=claims))
    assert finding.inputs == {"ship_from": ["NL"], "declared_origin": "VN"}
    with_site = CaseFacts(CHECK, claims=(*claims, claim("manufacturing_country", "VN")))
    assert run("R008", with_site) == []


def test_r008_leaves_conflicting_declarations_to_r002():
    claims = (
        claim("declared_origin", "DE"),
        claim("declared_origin", "CN"),
        claim("ship_from_country", "CN"),
    )
    assert run("R008", CaseFacts(CHECK, claims=claims)) == []


# R009


def test_r009_only_unreviewed_low_confidence_fields_rules_use():
    d = doc(
        "origin_declaration",
        field_("declared_origin", None, raw="P.R. China", confidence="0.40", ext="a"),
        field_("valid_from", "2024-05-10", confidence="0.70", ext="b"),  # R006 reads it (D-051)
        field_("valid_to", "2025-05-09", confidence="0.70", status="confirmed", ext="c"),
        field_("document_date", "2024-05-10", confidence="0.70", ext="d"),
        field_("document_number", "X-1", confidence="0.70", ext="e"),  # no rule reads it
    )
    findings = run("R009", CaseFacts(CHECK, documents=(d,)))
    assert sorted(f.key for f in findings) == ["ext:a", "ext:b", "ext:d"]


def test_findings_always_carry_evidence():
    facts = CaseFacts(
        CHECK,
        documents=(doc("bom"), doc("invoice", id_="d2")),
        claims=(
            claim("declared_origin", "DE"),
            claim("declared_origin", "CN"),
            claim("manufacturer", "a"),
            claim("manufacturer", "b"),
        ),
    )
    for rule in RULES:
        for finding in rule.check(facts, dict(rule.default_params)):
            assert finding.evidence, rule.rule_id


# R010


def recorded(value):
    return claim("declared_origin", value, "master_data", by="Product master data", place=ROW_PLACE)


def test_r010_recorded_origin_backed_by_no_document():
    # The gap R003 cannot see: recorded CN, documents DE, HQ NL (not equal to the record).
    facts = CaseFacts(
        CHECK,
        claims=(
            recorded("CN"),
            claim("hq_country", "NL", "master_data", place=ROW_PLACE),
            claim("declared_origin", "DE"),
        ),
    )
    (finding,) = run("R010", facts)
    assert finding.key == "case"
    assert finding.inputs == {"recorded_origin": "CN", "document_declared_origins": ["DE"]}
    assert finding.evidence[0].place == ROW_PLACE  # the product record comes first
    assert finding.evidence[1].place == DOC_PLACE
    assert "none of the 1 origin statements" in str(finding.explanation)


def test_r010_silent_when_one_document_backs_the_record():
    # Documents disagree among themselves (R002's job) but one says CN: the record has support.
    facts = CaseFacts(
        CHECK,
        claims=(recorded("CN"), claim("declared_origin", "DE"), claim("declared_origin", "CN")),
    )
    assert run("R010", facts) == []


def test_r010_silent_without_record_or_without_document_statements():
    assert run("R010", CaseFacts(CHECK, claims=(claim("declared_origin", "DE"),))) == []
    assert run("R010", CaseFacts(CHECK, claims=(recorded("CN"),))) == []  # R001's job


def test_r010_leaves_the_hq_copy_to_r003():
    # Recorded IE = HQ IE, no factory in IE: R003 fires and already lists the documents.
    base = (
        recorded("IE"),
        claim("hq_country", "IE", "master_data", place=ROW_PLACE),
        claim("declared_origin", "VN"),
    )
    assert len(run("R003", CaseFacts(CHECK, claims=base))) == 1
    assert run("R010", CaseFacts(CHECK, claims=base)) == []
    # A factory in IE silences R003, so R010 reports that the documents still say VN.
    with_site = CaseFacts(CHECK, claims=(*base, claim("manufacturing_country", "IE")))
    assert run("R003", with_site) == []
    assert len(run("R010", with_site)) == 1


def test_r010_spanish_text():
    facts = CaseFacts(CHECK, claims=(recorded("CN"), claim("declared_origin", "DE")))
    (finding,) = run("R010", facts)
    assert finding.title.render("es") == "Sus datos dicen origen CN; los documentos dicen DE"


# R011 (D-049)


def site(value, by="Supplier X"):
    return claim("manufacturing_country", value, by=by)


def test_r011_made_in_one_country_declared_as_another():
    facts = CaseFacts(CHECK, claims=(site("CN"), claim("declared_origin", "DE")))
    (finding,) = run("R011", facts)
    assert finding.key == "case"
    assert finding.inputs == {"manufacturing_countries": ["CN"], "declared_origin": "DE"}
    assert [str(e.note) for e in finding.evidence] == [
        "Supplier X names a manufacturing site in CN",
        "Supplier X declares origin DE",
    ]
    assert str(finding.title) == "Made in CN, but the declared origin is DE"
    assert "can be correct" in str(finding.explanation)
    assert "does not decide" in str(finding.explanation)
    assert RULES_BY_ID["R011"].severity == "medium"


def test_r011_silent_when_a_site_is_in_the_declared_country():
    facts = CaseFacts(CHECK, claims=(site("CN"), site("DE"), claim("declared_origin", "DE")))
    assert run("R011", facts) == []
    same = CaseFacts(CHECK, claims=(site("DE"), claim("declared_origin", "DE")))
    assert run("R011", same) == []


def test_r011_silent_without_a_site_or_a_single_declared_origin():
    assert run("R011", CaseFacts(CHECK, claims=(claim("declared_origin", "DE"),))) == []
    assert run("R011", CaseFacts(CHECK, claims=(site("CN"),))) == []  # R001's job
    conflicting = (site("CN"), claim("declared_origin", "DE"), claim("declared_origin", "TR"))
    assert run("R011", CaseFacts(CHECK, claims=conflicting)) == []  # R002's job


def test_r011_reads_only_the_documents_and_plain_statements():
    # Your product data is R010's job; preferential "EU" is not a country (D-048).
    facts = CaseFacts(CHECK, claims=(site("CN"), recorded("DE")))
    assert run("R011", facts) == []
    pref = ClaimFact(
        "declared_origin", "EU", "document", "Supplier X", DOC_PLACE, origin_kind="preferential"
    )
    assert run("R011", CaseFacts(CHECK, claims=(site("CN"), pref))) == []
    both = CaseFacts(CHECK, claims=(site("CN"), pref, claim("declared_origin", "DE")))
    assert run("R011", both)[0].inputs["declared_origin"] == "DE"


def test_r011_spanish_text():
    facts = CaseFacts(CHECK, claims=(site("CN"), claim("declared_origin", "DE")))
    (finding,) = run("R011", facts)
    assert finding.title.render("es") == "Fabricado en CN, pero el origen declarado es DE"
    assert "OriginIQ no decide" in finding.explanation.render("es")
    assert finding.evidence[0].note.render("es") == (
        "Supplier X indica una planta de fabricación en CN"
    )
