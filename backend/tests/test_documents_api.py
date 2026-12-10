"""Document upload, extraction and field review through the API, with a real database."""

import hashlib
import uuid

from sqlalchemy import select

from app.db.models import AuditLog, Workspace
from tests.conftest import requires_db
from tests.pdf_factory import make_pdf

pytestmark = requires_db


def upload(client, ws, name, data, **form):
    return client.post(
        f"/api/v1/workspaces/{ws.id}/documents", files={"file": (name, data)}, data=form
    )


def field(body, name):
    return next(e for e in body["extractions"] if e["field_name"] == name)


def review(client, ws, extraction_id, **body):
    return client.patch(f"/api/v1/workspaces/{ws.id}/extractions/{extraction_id}", json=body)


def test_upload_stores_file_by_hash_and_extracts_fields(
    client, workspace, upload_dir, golden_pdf, db_session
):
    data = golden_pdf("case1_declaration.pdf")
    res = upload(client, workspace, "case1_declaration.pdf", data)
    assert res.status_code == 201, res.text
    body = res.json()
    sha = hashlib.sha256(data).hexdigest()
    assert body["sha256"] == sha
    assert (body["doc_type"], body["doc_type_source"], body["status"]) == (
        "origin_declaration",
        "detected",
        "extracted",
    )
    assert body["page_count"] == 1 and body["field_count"] == 13
    assert (upload_dir / str(workspace.id) / f"{sha}.pdf").read_bytes() == data

    origin = field(body, "declared_origin")
    assert (origin["raw_value"], origin["value"], origin["review_status"]) == (
        "Germany",
        "DE",
        "pending",
    )
    page_text = body["pages"][0]["text"]
    assert page_text[origin["span_start"] : origin["span_end"]] == "Germany"

    audit = db_session.scalar(select(AuditLog).where(AuditLog.entity_id == uuid.UUID(body["id"])))
    assert audit.action == "document.upload"
    assert audit.after["fields"] == 13


def test_same_file_twice_returns_the_existing_document(client, workspace, upload_dir, golden_pdf):
    data = golden_pdf("case1_invoice.pdf")
    first = upload(client, workspace, "a.pdf", data)
    second = upload(client, workspace, "renamed.pdf", data)
    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"]
    assert len(client.get(f"/api/v1/workspaces/{workspace.id}/documents").json()) == 1


def test_list_counts_low_confidence_fields(client, workspace, upload_dir, golden_pdf):
    upload(client, workspace, "case3_declaration.pdf", golden_pdf("case3_declaration.pdf"))
    (doc,) = client.get(f"/api/v1/workspaces/{workspace.id}/documents").json()
    assert (doc["field_count"], doc["pending_count"], doc["low_confidence_count"]) == (8, 8, 1)


def test_user_can_set_the_document_type(client, workspace, upload_dir):
    res = upload(client, workspace, "x.pdf", make_pdf([["Some notes"]]), doc_type="tech_sheet")
    assert (res.json()["doc_type"], res.json()["doc_type_source"]) == ("tech_sheet", "user")


def test_pdf_without_text_is_flagged(client, workspace, upload_dir):
    res = upload(client, workspace, "scan.pdf", make_pdf([[]]))
    assert res.status_code == 201
    assert (res.json()["status"], res.json()["field_count"]) == ("no_text", 0)


def test_bad_upload_returns_400_and_stores_nothing(client, workspace, upload_dir):
    res = upload(client, workspace, "fake.pdf", b"PK\x03\x04 not a pdf")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_pdf"
    assert not upload_dir.exists()


def test_file_name_never_becomes_a_path(client, workspace, upload_dir, golden_pdf):
    res = upload(client, workspace, "../../evil.pdf", golden_pdf("case2_invoice.pdf"))
    assert res.status_code == 201
    stored = list(upload_dir.rglob("*.pdf"))
    assert [p.name for p in stored] == [f"{res.json()['sha256']}.pdf"]
    assert stored[0].parent == upload_dir / str(workspace.id)


def test_download_returns_the_original_bytes(client, workspace, upload_dir, golden_pdf):
    data = golden_pdf("case2_certificate.pdf")
    doc_id = upload(client, workspace, "cert.pdf", data).json()["id"]
    res = client.get(f"/api/v1/workspaces/{workspace.id}/documents/{doc_id}/file")
    assert res.status_code == 200
    assert res.content == data
    assert res.headers["content-type"] == "application/pdf"
    assert res.headers["content-disposition"].startswith("attachment")
    assert res.headers["x-content-type-options"] == "nosniff"


def test_documents_of_another_workspace_are_hidden(
    client, workspace, upload_dir, golden_pdf, db_session
):
    body = upload(client, workspace, "c.pdf", golden_pdf("case1_invoice.pdf")).json()
    other = Workspace(name=f"other-{uuid.uuid4()}")
    db_session.add(other)
    db_session.commit()
    base = f"/api/v1/workspaces/{other.id}"
    assert client.get(f"{base}/documents/{body['id']}").status_code == 404
    assert client.get(f"{base}/documents/{body['id']}/file").status_code == 404
    extraction_id = body["extractions"][0]["id"]
    assert review(client, other, extraction_id, action="confirm").status_code == 404


# ---------------------------------------------------------------- review


def test_reviewer_corrects_a_low_confidence_field_and_it_is_audited(
    client, workspace, upload_dir, golden_pdf, db_session
):
    body = upload(client, workspace, "d.pdf", golden_pdf("case3_declaration.pdf")).json()
    origin = field(body, "declared_origin")
    assert (origin["raw_value"], origin["value"], origin["low_confidence"]) == (
        "P.R. China",
        None,
        True,
    )

    # Confirming a value the system did not understand is refused.
    res = review(client, workspace, origin["id"], action="confirm")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "needs_correction"

    res = review(client, workspace, origin["id"], action="correct", value="China", note="PRC = CN")
    assert res.status_code == 200, res.text
    fixed = res.json()
    assert (fixed["review_status"], fixed["corrected_value"], fixed["value"]) == (
        "corrected",
        "CN",
        "CN",
    )
    # The machine's reading is kept next to the correction.
    assert (fixed["raw_value"], fixed["normalized_value"]) == ("P.R. China", None)
    assert fixed["reviewed_by"] == "analyst@demo.invalid"

    audit = db_session.scalar(select(AuditLog).where(AuditLog.entity_id == uuid.UUID(origin["id"])))
    assert audit.action == "extraction.correct"
    assert audit.before["review_status"] == "pending"
    assert audit.after == {
        "review_status": "corrected",
        "corrected_value": "CN",
        "review_note": "PRC = CN",
    }

    detail = client.get(f"/api/v1/workspaces/{workspace.id}/documents/{body['id']}").json()
    assert detail["low_confidence_count"] == 0


def test_confirm_reject_and_change_of_mind(client, workspace, upload_dir, golden_pdf):
    body = upload(client, workspace, "i.pdf", golden_pdf("case1_invoice.pdf")).json()
    part = field(body, "part_number")
    assert review(client, workspace, part["id"], action="confirm").json()["review_status"] == (
        "confirmed"
    )
    rejected = review(client, workspace, part["id"], action="reject").json()
    assert (rejected["review_status"], rejected["value"]) == ("rejected", "QCBL6024")
    corrected = review(client, workspace, part["id"], action="correct", value="qc-bl60-24b").json()
    assert corrected["value"] == "QCBL6024B"
    back = review(client, workspace, part["id"], action="confirm").json()
    assert (back["review_status"], back["corrected_value"]) == ("confirmed", None)


def test_invalid_correction_is_refused(client, workspace, upload_dir, golden_pdf):
    body = upload(client, workspace, "d.pdf", golden_pdf("case2_declaration.pdf")).json()
    date_field = field(body, "document_date")
    assert date_field["low_confidence"] is True  # 10/05/2024 is ambiguous
    res = review(client, workspace, date_field["id"], action="correct", value="10/05/2024")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_value"
    res = review(client, workspace, date_field["id"], action="correct")
    assert res.json()["error"]["code"] == "value_required"
    ok = review(client, workspace, date_field["id"], action="correct", value="2024-05-10")
    assert ok.json()["value"] == "2024-05-10"


def test_extraction_notes_and_errors_in_spanish(client, workspace, upload_dir, golden_pdf):
    """D-041: extraction notes and error messages follow Accept-Language; codes do not."""
    es = {"Accept-Language": "es"}
    body = upload(client, workspace, "case1.pdf", golden_pdf("case1_declaration.pdf")).json()
    detail = client.get(f"/api/v1/workspaces/{workspace.id}/documents/{body['id']}", headers=es)
    reasons = [e["confidence_reason"] for e in detail.json()["extractions"]]
    assert reasons and all(
        r.startswith(("Encontrado", "«", "País", "Tras", "No hay")) for r in reasons
    )

    missing = client.get(f"/api/v1/workspaces/{workspace.id}/documents/{uuid.uuid4()}", headers=es)
    assert missing.status_code == 404
    assert missing.json()["error"] == {
        "code": "http_404",
        "message": "No se encontró el documento",
        "details": {},
    }
    bad = client.post(
        f"/api/v1/workspaces/{workspace.id}/documents",
        files={"file": ("x.pdf", b"not a pdf at all")},
        headers=es,
    )
    assert bad.json()["error"]["message"] == "El archivo no es un PDF."


def test_detail_names_the_case_the_document_belongs_to(client, workspace, upload_dir, golden_pdf):
    data = golden_pdf("case1_declaration.pdf")
    doc = upload(client, workspace, "case1_declaration.pdf", data).json()
    base = f"/api/v1/workspaces/{workspace.id}"
    assert client.get(f"{base}/documents/{doc['id']}").json()["case_title"] is None

    case = client.post(f"{base}/cases", json={"title": "Breadcrumb case"}).json()
    res = client.post(f"{base}/cases/{case['id']}/documents", json={"document_id": doc["id"]})
    assert res.status_code == 200, res.text
    body = client.get(f"{base}/documents/{doc['id']}").json()
    assert body["case_id"] == case["id"]
    assert body["case_title"] == "Breadcrumb case"
