"""Practice cases 2-4 (data/practice/0N-*/, guides in docs/practice/) work as the guides say.

Each test walks one guide's steps in order and checks every expected result, so the
guides and their answer keys stay true when the code changes. The practice day is fixed
here; on another day only the checklist's "days left" differ.
"""

import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.db.models import DocumentExtraction, Product, Supplier
from app.services import cases, checklist, documents, imports, info_requests
from tests.conftest import REPO_ROOT, requires_db

pytestmark = requires_db

PRACTICE = REPO_ROOT / "data" / "practice"
PRACTICE_DAY = date(2026, 12, 15)
ACTOR = "owner@demo.invalid"


# ------------------------------------------------------------------ helpers


def run_import(session, workspace, kind: str, name: str, data: bytes):
    batch = imports.create_import(session, workspace.id, kind, name, data)
    imports.apply_mapping(session, batch, batch.mapping or {})
    report = batch.validation_report
    return report, imports.commit_import(session, batch, ACTOR)


def row_issues(report) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for issue in report["issues"]:
        out.setdefault(issue["row"], []).append(issue["code"])
    return out


def find(session, workspace, model, column, value):
    return session.scalar(select(model).where(model.workspace_id == workspace.id, column == value))


def open_rules(case: dict) -> set[str]:
    return {f["rule_id"] for f in case["flags"] if f["status"] == "open"}


def flag(case: dict, rule_id: str) -> dict:
    (found,) = [f for f in case["flags"] if f["rule_id"] == rule_id and f["status"] == "open"]
    return found


def edit_products(data: bytes, changes: dict[str, dict[int, str]]) -> bytes:
    """What the owner does in Excel: {sku: {column index: new value}}."""
    wb = load_workbook(io.BytesIO(data))
    ws = wb["Products"]
    for row in ws.iter_rows(min_row=4):
        for col, value in changes.get(row[0].value, {}).items():
            row[col].value = value
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


NAME, HS, ORIGIN = 1, 5, 8  # product sheet columns


class Practice:
    """One practice case in the API, the way the owner clicks through it."""

    def __init__(self, session, workspace, client, upload_dir, folder: str):
        self.session, self.workspace, self.client = session, workspace, client
        self.upload_dir, self.root = upload_dir, PRACTICE / folder
        self.base = f"/api/v1/workspaces/{workspace.id}"
        self.case = None
        self.docs: dict[str, object] = {}

    def imports(self, stem: str):
        sup = run_import(
            self.session,
            self.workspace,
            "suppliers",
            f"suppliers_{stem}.csv",
            (self.root / f"suppliers_{stem}.csv").read_bytes(),
        )
        prod = run_import(
            self.session,
            self.workspace,
            "products",
            f"products_{stem}.xlsx",
            (self.root / f"products_{stem}.xlsx").read_bytes(),
        )
        return sup, prod

    def open_case(self, title: str, supplier_code: str, sku: str):
        supplier = find(
            self.session, self.workspace, Supplier, Supplier.supplier_code, supplier_code
        )
        product = find(self.session, self.workspace, Product, Product.sku, sku)
        self.case = cases.create_case(
            self.session,
            self.workspace.id,
            title,
            ACTOR,
            supplier_id=supplier.id,
            product_id=product.id,
            check_date=PRACTICE_DAY,
        )
        return supplier, product

    def attach(self, sub: str, *names: str) -> None:
        for name in names:
            data = (self.root / sub / name).read_bytes()
            document, _ = documents.upload_document(
                self.session, self.workspace.id, name, data, ACTOR, self.upload_dir
            )
            cases.attach_document(self.session, self.case, document.id, ACTOR)
            self.docs[name] = document

    def detach(self, name: str) -> None:
        res = self.client.delete(f"{self.base}/cases/{self.case.id}/documents/{self.docs[name].id}")
        assert res.status_code in (200, 204), res.text

    def analyze(self) -> dict:
        res = self.client.post(f"{self.base}/cases/{self.case.id}/analyze")
        assert res.status_code == 200, res.text
        body = res.json()
        self.last_counts = body.get("counts") or body.get("result")
        return body["case"]

    def detail(self) -> dict:
        res = self.client.get(f"{self.base}/cases/{self.case.id}")
        assert res.status_code == 200, res.text
        return res.json()

    def confirm_fields(self, skip=()) -> int:
        """Confirm every field still pending in the case's PDFs (the document screen)."""
        ids = [d.id for d in self.docs.values()]
        pending = self.session.scalars(
            select(DocumentExtraction).where(
                DocumentExtraction.document_id.in_(ids),
                DocumentExtraction.review_status == "pending",
            )
        ).all()
        pending = [e for e in pending if e.id not in skip]
        for e in pending:
            res = self.client.patch(f"{self.base}/extractions/{e.id}", json={"action": "confirm"})
            assert res.status_code == 200, res.text
        return len(pending)

    def confirm_matches(self, case: dict, only=None) -> list[str]:
        """Confirm suggested matches (the "Names and fields" tab); returns their codes."""
        codes = []
        for m in case["matches"]:
            if m["status"] != "pending" or (only and m["entity"]["code"] not in only):
                continue
            res = self.client.post(
                f"{self.base}/match-candidates/{m['id']}/decision", json={"decision": "confirm"}
            )
            assert res.status_code == 200, res.text
            codes.append(m["entity"]["code"])
        return sorted(set(codes))

    def decide(self, flag_id: str, decision: str, note: str) -> None:
        res = self.client.post(
            f"{self.base}/flags/{flag_id}/decision", json={"decision": decision, "note": note}
        )
        assert res.status_code == 200, res.text


@pytest.fixture
def practice(db_session, workspace, client, upload_dir):
    return lambda folder: Practice(db_session, workspace, client, upload_dir, folder)


# ------------------------------------------------------------------ case 2: valves


def test_case2_valves(practice, db_session, workspace):
    p = practice("02-valves")
    (sup_report, sup_done), (prod_report, prod_done) = p.imports("valves")
    # Step 1: one warning each; nothing blocks.
    assert row_issues(sup_report) == {3: ["unknown_role"]}
    assert sup_done == {"created": 3, "updated": 0, "unchanged": 0, "skipped": 0}
    assert row_issues(prod_report) == {7: ["gtin_check_digit"]}
    assert prod_done == {"created": 4, "updated": 0, "unchanged": 0, "skipped": 0}

    # Steps 2-3: the case with the 2025 declaration and two invoices.
    supplier, product = p.open_case("Practice 2: solenoid valve from Brandt", "P-201", "PX-6001")
    p.attach(
        "documents",
        "valves_declaration_2025.pdf",
        "valves_invoice_2025-11.pdf",
        "valves_invoice_2026-01.pdf",
    )
    first = p.analyze()
    assert open_rules(first) == {"R006"}
    r006 = flag(first, "R006")
    assert r006["inputs"]["invoice_dates"] == ["2026-01-22"]  # November is covered
    assert first["needs_review"] == []
    assert p.confirm_matches(first) == ["P-201"]
    p.confirm_fields()
    assert p.detail()["next_step"] == "review_flags"

    # Step 4: waiting for the 2026 declaration.
    p.decide(r006["id"], "needs_info", "Asked Brandt for the 2026 long-term declaration")
    (asked,) = info_requests.open_requests(db_session, workspace.id, supplier.id)
    assert asked.line.key == "req.R006.covering"
    assert "2026-01-22" in str(asked.line)
    assert p.detail()["next_step"] == "waiting_for_info"

    # Step 5: a new shipment arrives -> the decision no longer matches the facts.
    p.attach("arrive-later", "valves_invoice_2026-03.pdf")
    second = p.analyze()
    r006 = flag(second, "R006")
    assert r006["inputs"]["invoice_dates"] == ["2026-01-22", "2026-03-10"]
    assert r006["review_status"] == "unreviewed"  # reopened
    p.decide(r006["id"], "needs_info", "Two shipments now: January and March. Still waiting.")

    # Step 6: the 2026 declaration arrives. The 2025 one now only "expired" on the
    # check date; it still covers the November 2025 invoice, so it is kept.
    p.attach("arrive-later", "valves_declaration_2026.pdf")
    third = p.analyze()
    assert open_rules(third) == {"R006"}
    r006 = flag(third, "R006")
    assert r006["document_id"] == str(p.docs["valves_declaration_2025.pdf"].id)
    assert r006["inputs"]["valid_to"] == "2025-12-31"
    assert "invoice_dates" not in r006["inputs"]
    assert r006["review_status"] == "unreviewed"  # reopened again: different facts
    p.decide(r006["id"], "accept", "Replaced by BP-LTD-2026-0042; kept for the 2025 shipment.")

    # Step 7: checklist -> the 2026 declaration ends this month.
    checklist.add_requirement(
        db_session,
        workspace.id,
        ACTOR,
        supplier_id=supplier.id,
        product_id=product.id,
        doc_type="origin_declaration",
    )
    items = checklist.build_checklist(db_session, workspace.id, PRACTICE_DAY).items
    status = {(i.product_sku, i.doc_type): (i.status, i.days_left) for i in items}
    assert status[("PX-6001", "origin_declaration")] == ("due_soon", 16)


# ------------------------------------------------------------------ case 3: sensor


def test_case3_sensor(practice, db_session, workspace, client):
    p = practice("03-sensor")
    (sup_report, sup_done), (prod_report, prod_done) = p.imports("sensor")
    # Step 1: "Taiwan" -> TW, missing HQ, missing code.
    assert row_issues(sup_report) == {
        2: ["country_converted"],
        4: ["missing"],
        5: ["missing"],
    }
    assert sup_done == {"created": 3, "updated": 0, "unchanged": 0, "skipped": 1}
    assert row_issues(prod_report) == {4: ["country_converted"], 8: ["missing"]}
    assert prod_done == {"created": 4, "updated": 0, "unchanged": 0, "skipped": 1}
    sensor = find(db_session, workspace, Product, Product.sku, "PX-7001")
    assert sensor.origin_country_recorded == "CN"

    # Steps 2-3: the case.
    p.open_case("Practice 3: M18 sensor from Kestrel", "P-301", "PX-7001")
    p.attach("documents", "sensor_invoice.pdf", "sensor_declaration.pdf", "sensor_bom_r3.pdf")
    first = p.analyze()
    assert open_rules(first) == {"R004", "R007", "R010"}
    assert flag(first, "R010")["inputs"] == {
        "recorded_origin": "CN",
        "document_declared_origins": ["VN"],
    }
    assert flag(first, "R007")["inputs"] == {"lines": 7, "incomplete": 1, "without_origin": 1}
    assert flag(first, "R007")["severity"] == "medium"
    assert p.confirm_matches(first) == ["P-301"]
    p.confirm_fields()

    # Step 4: decisions while the supplier is asked.
    p.decide(flag(first, "R010")["id"], "needs_info", "Asked Kestrel what is done in Bac Ninh")
    p.decide(flag(first, "R007")["id"], "needs_info", "Asked Kestrel for the resin origin")
    p.decide(
        flag(first, "R004")["id"],
        "accept",
        "Kestrel Sensortech (Vietnam) is Kestrel's own plant in Bac Ninh; the declaration says so.",
    )

    supplier = find(db_session, workspace, Supplier, Supplier.supplier_code, "P-301")
    lines = {r.line.key for r in info_requests.open_requests(db_session, workspace.id, supplier.id)}
    assert lines == {"req.R007", "req.R010"}  # the accepted R004 is not asked about

    # Step 5: the answer arrives; revision 3 of the BOM is replaced by revision 4.
    p.attach("arrive-later", "sensor_bom_r4.pdf", "sensor_process_statement.pdf")
    p.detach("sensor_bom_r3.pdf")
    second = p.analyze()
    assert open_rules(second) == {"R004", "R010"}
    r007 = next(f for f in second["flags"] if f["rule_id"] == "R007")
    assert (r007["status"], r007["resolved_reason"]) == ("resolved", "document_removed")
    statement = next(
        d for d in second["documents"] if d["file_name"] == "sensor_process_statement.pdf"
    )
    assert statement["doc_type"] == "other"

    # Step 6: only PX-7001 changes in the ERP (PX-7002 has no evidence) + the error row.
    data = edit_products(
        (p.root / "products_sensor.xlsx").read_bytes(),
        {"PX-7001": {ORIGIN: "VN"}, "PX-7005": {NAME: "Reflector 50 mm"}},
    )
    report, done = run_import(db_session, workspace, "products", "products_sensor.xlsx", data)
    assert done == {"created": 1, "updated": 1, "unchanged": 3, "skipped": 0}
    third = p.analyze()
    assert open_rules(third) == {"R004"}

    # Step 7: the owner records the conclusion, citing the declaration and the site.
    chosen = [
        c["id"]
        for c in third["claims"]
        if c["source_kind"] == "document"
        and c["claim_type"] in ("declared_origin", "manufacturing_country")
        and c["source"]["document_id"] == str(p.docs["sensor_declaration.pdf"].id)
    ]
    assert len(chosen) == 2
    res = client.post(
        f"{p.base}/cases/{p.case.id}/conclusion",
        json={
            "country": "VN",
            "origin_kind": "non_preferential",
            "claim_ids": chosen,
            "note": "Process statement: SMT, assembly, calibration in Bac Ninh. "
            "Broker to confirm this is the last substantial transformation.",
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["conclusions"][0]["country"] == "VN"


# ------------------------------------------------------------------ case 4: gearbox


def test_case4_gearbox(practice, db_session, workspace, client):
    p = practice("04-gearbox")
    (sup_report, sup_done), (prod_report, prod_done) = p.imports("gearbox")
    # Step 1: "UK" -> GB (warning), "England" (error); EU as an origin (error).
    assert row_issues(sup_report) == {2: ["country_converted"], 5: ["invalid_country"]}
    assert sup_done == {"created": 3, "updated": 0, "unchanged": 0, "skipped": 1}
    assert row_issues(prod_report) == {7: ["unknown_supplier"], 8: ["invalid_country"]}
    assert prod_done == {"created": 4, "updated": 0, "unchanged": 0, "skipped": 1}

    # Step 2: the case; the owner confirms every field except the doubtful date.
    p.open_case("Practice 4: RH90 gearbox via Harwick", "P-401", "PX-8001")
    p.attach(
        "documents", "gearbox_invoice.pdf", "gearbox_declaration.pdf", "gearbox_certificate.pdf"
    )
    date_field = db_session.scalar(
        select(DocumentExtraction).where(
            DocumentExtraction.document_id == p.docs["gearbox_certificate.pdf"].id,
            DocumentExtraction.field_name == "document_date",
        )
    )
    assert (date_field.raw_value, date_field.normalized_value) == ("04/05/2026", "2026-05-04")
    assert date_field.confidence < Decimal("0.80")
    confirmed = p.confirm_fields(skip={date_field.id})
    assert confirmed > 20

    # Step 3: five flags at once.
    first = p.analyze()
    assert open_rules(first) == {"R002", "R003", "R004", "R005", "R009"}
    assert flag(first, "R002")["inputs"]["declared_origins"] == ["IT", "RO"]  # EU is apart
    assert flag(first, "R003")["inputs"]["recorded_origin"] == "GB"
    assert flag(first, "R005")["inputs"]["part_number"] == "RH90-20"
    # The date was read (as 4 May), only not surely: it is not in "fields to review
    # first" (that list is for fields with no value); the R009 flag leads to it.
    assert first["needs_review"] == []
    assert flag(first, "R009")["document_id"] == str(p.docs["gearbox_certificate.pdf"].id)
    preferential = [c for c in first["claims"] if c.get("origin_kind") == "preferential"]
    assert [(c["value"], c["preference_agreement"]) for c in preferential] == [
        ("EU", "EU-UK Trade and Cooperation Agreement")
    ]
    # OMR Drives is in no supplier list: it stays unmatched. RH90-20 -> PX-8001 is
    # suggested, but nothing proves it yet: it waits for the supplier's answer.
    suggested = {m["entity"]["code"] for m in first["matches"] if m["status"] == "pending"}
    assert suggested == {"P-401", "P-402", "PX-8001"}
    assert p.confirm_matches(first, only={"P-401", "P-402"}) == ["P-401", "P-402"]

    # Step 4: Romanian dates are day/month -> 4 May 2026, as read. R009 goes away.
    res = client.patch(f"{p.base}/extractions/{date_field.id}", json={"action": "confirm"})
    assert res.status_code == 200, res.text
    second = p.analyze()
    assert open_rules(second) == {"R002", "R003", "R004", "R005"}
    for rule in ("R002", "R003", "R004", "R005"):
        p.decide(flag(second, rule)["id"], "needs_info", f"Asked Harwick ({rule})")
    supplier = find(db_session, workspace, Supplier, Supplier.supplier_code, "P-401")
    lines = {r.line.key for r in info_requests.open_requests(db_session, workspace.id, supplier.id)}
    assert lines == {"req.R002", "req.R003", "req.R004", "req.R005"}
    assert p.detail()["next_step"] == "review_fields"  # the part-number match still waits

    # Step 5: the corrected declaration replaces the first one.
    p.attach("arrive-later", "gearbox_declaration_r1.pdf")
    p.detach("gearbox_declaration.pdf")
    third = p.analyze()
    assert open_rules(third) == {"R003", "R004", "R005"}
    r002 = next(f for f in third["flags"] if f["rule_id"] == "R002")
    assert r002["resolved_reason"] == "document_removed"
    assert flag(third, "R004")["inputs"]["manufacturers"] == [
        "officine meccaniche orsolini",
        "omr drives",
    ]
    # Same facts as when decided: the R004 decision holds (no reopen).
    assert flag(third, "R004")["review_status"] == "needs_info"
    # The R1 note says RH90-20 is OMR's reference for OMO-RH90-20: now confirm the match.
    # R005 stays (the number is still not yours) but its facts changed: it reopens.
    p.confirm_fields()
    assert p.confirm_matches(third) == ["P-402", "PX-8001"]
    third = p.analyze()
    assert open_rules(third) == {"R003", "R004", "R005"}
    assert flag(third, "R005")["inputs"]["match_status"] == "confirmed"
    assert flag(third, "R005")["review_status"] == "unreviewed"

    # Step 6: fix the ERP (PX-8001 only) and the EU row.
    data = edit_products(
        (p.root / "products_gearbox.xlsx").read_bytes(),
        {"PX-8001": {ORIGIN: "RO"}, "PX-8005": {ORIGIN: ""}},
    )
    report, done = run_import(db_session, workspace, "products", "products_gearbox.xlsx", data)
    assert done == {"created": 1, "updated": 1, "unchanged": 3, "skipped": 0}
    fourth = p.analyze()
    assert open_rules(fourth) == {"R004", "R005"}

    # Step 7: both remaining flags are explained by the corrected declaration.
    p.decide(flag(fourth, "R004")["id"], "accept", "OMR Drives is Orsolini's plant (decl. R1)")
    p.decide(flag(fourth, "R005")["id"], "accept", "RH90-20 = OMO-RH90-20 per decl. R1 note")
    final = p.analyze()
    assert open_rules(final) == {"R004", "R005"}
    assert all(f["review_status"] == "accepted" for f in final["flags"] if f["status"] == "open")
    assert p.detail()["next_step"] == "report"

    # Step 8: the conclusion is about non-preferential origin; the EU claim stays apart.
    r1 = str(p.docs["gearbox_declaration_r1.pdf"].id)
    chosen = [
        c["id"]
        for c in final["claims"]
        if c["source"]["document_id"] in (r1, str(p.docs["gearbox_certificate.pdf"].id))
        and c["claim_type"] == "declared_origin"
    ]
    assert len(chosen) == 2
    res = client.post(
        f"{p.base}/cases/{p.case.id}/conclusion",
        json={
            "country": "RO",
            "origin_kind": "non_preferential",
            "claim_ids": chosen,
            "note": "Corrected declaration and chamber certificate agree. "
            "The EU preferential claim on the invoice is a separate question for the broker.",
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["conclusions"][0]["country"] == "RO"
