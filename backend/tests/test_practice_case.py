"""The owner's practice case (data/practice/, guide in docs/practice/) works as the guide says.

Walks the guide's steps in order and checks each expected result, so the guide and the
answer key (docs/practice/soluciones.md) stay true when the code changes.
"""

import io
from datetime import date

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.db.models import Product, Supplier
from app.services import cases, checklist, documents, imports
from tests.conftest import REPO_ROOT, requires_db

pytestmark = requires_db

PRACTICE = REPO_ROOT / "data" / "practice"
PRACTICE_DAY = date(2026, 12, 8)
ACTOR = "owner@demo.invalid"
PDFS = ("practice_invoice.pdf", "practice_declaration.pdf", "practice_certificate.pdf")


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


def fixed_products(data: bytes) -> bytes:
    """What the owner does in Excel: fix the two red rows and the recorded origin."""
    wb = load_workbook(io.BytesIO(data))
    ws = wb["Products"]
    for row in ws.iter_rows(min_row=4):
        sku, hs, relation, origin = row[0], row[5], row[7], row[8]
        if sku.value == "PX-5001":
            origin.value = "TR"
        if hs.value == "pending":
            hs.value = "3926.90"
        if relation.value == "provides":
            relation.value = "manufactures"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def find(session, workspace, model, column, value):
    return session.scalar(select(model).where(model.workspace_id == workspace.id, column == value))


def open_rules(case: dict) -> set[str]:
    return {f["rule_id"] for f in case["flags"] if f["status"] == "open"}


@pytest.fixture
def imported(db_session, workspace):
    suppliers = run_import(
        db_session,
        workspace,
        "suppliers",
        "practice_suppliers.csv",
        (PRACTICE / "practice_suppliers.csv").read_bytes(),
    )
    products = run_import(
        db_session,
        workspace,
        "products",
        "practice_products.xlsx",
        (PRACTICE / "practice_products.xlsx").read_bytes(),
    )
    return suppliers, products


def test_step1_imports_catch_the_planted_problems(imported):
    (sup_report, sup_done), (prod_report, prod_done) = imported
    assert row_issues(sup_report) == {
        2: ["country_converted"],
        4: ["duns_format"],
        5: ["country_converted"],
        6: ["duplicate"],
        7: ["missing"],
        8: ["invalid_country"],
    }
    assert sup_done == {"created": 4, "updated": 0, "unchanged": 0, "skipped": 3}
    assert row_issues(prod_report) == {
        7: ["invalid_hs"],
        8: ["unknown_supplier"],
        9: ["invalid_relation"],
    }
    assert prod_done == {"created": 4, "updated": 0, "unchanged": 0, "skipped": 2}


def test_step1_corrected_supplier_file_fixes_the_red_rows(db_session, workspace):
    """The owner downloads the corrected copy, fixes the three red rows, uploads it again."""
    data = (PRACTICE / "practice_suppliers.csv").read_bytes()
    batch = imports.create_import(
        db_session, workspace.id, "suppliers", "practice_suppliers.csv", data
    )
    imports.apply_mapping(db_session, batch, batch.mapping or {})
    imports.commit_import(db_session, batch, ACTOR)
    corrected, name = imports.corrected_copy(batch, "es")
    assert name.endswith(".xlsx")

    wb = load_workbook(io.BytesIO(corrected))
    ws = wb.worksheets[0]
    assert ws["C2"].value == "PT"  # "Portugal" written back as a country code
    assert (ws["A6"].value, ws["B7"].value, ws["C8"].value) == ("P-101", None, "Portgal")
    ws["B7"] = "Ferrantelli Valvole S.p.A."
    ws["C8"] = "PT"
    ws.delete_rows(6)  # the duplicate of P-101
    out = io.BytesIO()
    wb.save(out)

    report, done = run_import(db_session, workspace, "suppliers", name, out.getvalue())
    assert report["error_count"] == 0
    assert done == {"created": 2, "updated": 0, "unchanged": 4, "skipped": 0}


def test_whole_practice_from_flags_to_checklist(
    db_session, workspace, client, upload_dir, imported
):
    base = f"/api/v1/workspaces/{workspace.id}"
    supplier = find(db_session, workspace, Supplier, Supplier.supplier_code, "P-101")
    product = find(db_session, workspace, Product, Product.sku, "PX-5001")
    case = cases.create_case(
        db_session,
        workspace.id,
        "Practice — hydraulic hose from Altamira",
        ACTOR,
        supplier_id=supplier.id,
        product_id=product.id,
        check_date=PRACTICE_DAY,
    )
    for name in PDFS:
        data = (PRACTICE / "documents" / name).read_bytes()
        document, _ = documents.upload_document(
            db_session, workspace.id, name, data, ACTOR, upload_dir
        )
        cases.attach_document(db_session, case, document.id, ACTOR)

    def analyze() -> dict:
        res = client.post(f"{base}/cases/{case.id}/analyze")
        assert res.status_code == 200, res.text
        return res.json()["case"]

    # Step 3: first analysis -> exactly the three planted flags.
    first = analyze()
    assert open_rules(first) == {"R003", "R005", "R009"}
    (pending,) = first["needs_review"]
    assert pending["field_name"] == "declared_origin"
    assert pending["document_name"] == "practice_declaration.pdf"
    # Both suppliers named in the documents are suggested, waiting for a person.
    suggested = {m["entity"]["code"] for m in first["matches"] if m["status"] == "pending"}
    assert {"P-101", "P-102"} <= suggested

    # Step 4: the owner corrects "Republic of Türkiye" to Turkey -> R009 goes away.
    res = client.patch(
        f"{base}/extractions/{pending['extraction_id']}",
        json={"action": "correct", "value": "Turkey"},
    )
    assert res.status_code == 200, res.text
    assert open_rules(analyze()) == {"R003", "R005"}

    # Step 5: fix the spreadsheet in Excel and import it again -> R003 goes away.
    data = fixed_products((PRACTICE / "practice_products.xlsx").read_bytes())
    report, done = run_import(db_session, workspace, "products", "practice_products.xlsx", data)
    assert done == {"created": 2, "updated": 1, "unchanged": 3, "skipped": 0}
    (changed,) = [r for r in report["rows"] if r.get("action") == "update"]
    assert changed["clean"]["sku"] == "PX-5001"
    third = analyze()
    assert open_rules(third) == {"R005"}

    # Step 6: R005 cannot be settled from the papers: "needs info", note kept.
    r005 = next(f for f in third["flags"] if f["rule_id"] == "R005")
    res = client.post(
        f"{base}/flags/{r005['id']}/decision",
        json={"decision": "needs_info", "note": "Asked Altamira for a part-number cross-reference"},
    )
    assert res.status_code == 200, res.text

    # Step 8: checklist -> declaration due soon, certificate for the fitting missing.
    fitting = find(db_session, workspace, Product, Product.sku, "PX-5002")
    for product_id, doc_type in (
        (product.id, "origin_declaration"),
        (fitting.id, "origin_certificate"),
    ):
        checklist.add_requirement(
            db_session,
            workspace.id,
            ACTOR,
            supplier_id=supplier.id,
            product_id=product_id,
            doc_type=doc_type,
        )
    items = checklist.build_checklist(db_session, workspace.id, PRACTICE_DAY).items
    status = {(i.product_sku, i.doc_type): (i.status, i.days_left) for i in items}
    assert status == {
        ("PX-5001", "origin_declaration"): ("due_soon", 52),
        ("PX-5002", "origin_certificate"): ("missing", None),
    }
