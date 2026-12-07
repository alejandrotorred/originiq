"""Document checklist (Stage 9.1) and chase list with email drafts (Stage 9.2), D-043."""

import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import (
    AuditLog,
    Document,
    DocumentExtraction,
    DocumentRequirement,
    Supplier,
    Workspace,
)
from app.services.checklist import (
    ChecklistItem,
    DocDates,
    best_document,
    draft_email,
    item_status,
)
from app.services.demo import load_demo
from tests.conftest import requires_db

TODAY = date(2026, 12, 7)


# ---------------------------------------------------------------- pure functions


def test_item_status_covers_every_state_and_the_edges():
    def status(valid_to, has_document=True):
        return item_status(has_document=has_document, valid_to=valid_to, today=TODAY)

    assert status(None, has_document=False) == "missing"
    assert status(None) == "no_end_date"
    assert status(date(2026, 12, 6)) == "expired"  # yesterday
    assert status(TODAY) == "due_soon"  # still valid today
    assert status(date(2027, 2, 5)) == "due_soon"  # exactly 60 days left
    assert status(date(2027, 2, 6)) == "ok"  # 61 days left
    assert item_status(has_document=True, valid_to=TODAY, today=TODAY, due_soon_days=0) == (
        "due_soon"
    )


def _dates(name, valid_to=None, issued=None):
    return DocDates(SimpleNamespace(file_name=name), valid_to, False, issued)


def test_best_document_is_the_one_valid_longest_else_the_newest():
    old = _dates("old.pdf", valid_to=date(2026, 1, 1))
    new = _dates("new.pdf", valid_to=date(2027, 1, 1))
    undated = _dates("undated.pdf", issued=date(2026, 11, 1))
    assert best_document([old, undated, new]).document.file_name == "new.pdf"
    older_undated = _dates("a.pdf", issued=date(2025, 1, 1))
    assert best_document([older_undated, undated]).document.file_name == "undated.pdf"
    assert best_document([]) is None


def _item(**values) -> ChecklistItem:
    base = dict(
        id=uuid.uuid4(),
        supplier_id=uuid.uuid4(),
        supplier_code="S-1",
        supplier_name="Acme GmbH",
        product_id=None,
        product_sku=None,
        product_name=None,
        doc_type="origin_declaration",
        note=None,
        status="missing",
        document_id=None,
        document_name=None,
        case_id=None,
        valid_to=None,
        valid_to_checked=False,
        days_left=None,
        last_requested_at=None,
    )
    return ChecklistItem(**{**base, **values})


def test_draft_email_uses_only_the_given_data_in_both_languages():
    items = [
        _item(product_id=uuid.uuid4(), product_sku="PRD-1", product_name="Motor"),
        _item(status="expired", valid_to=date(2025, 5, 9), doc_type="origin_certificate"),
        _item(status="due_soon", valid_to=date(2027, 1, 31), product_sku="PRD-2"),
    ]
    subject, body = draft_email("Acme GmbH", items, "en")
    assert subject == "Documents needed from Acme GmbH"
    assert body.startswith("Hello Acme GmbH team,")
    assert "- Supplier declaration of origin for PRD-1 Motor: we do not have one on file." in body
    assert "covering all products you supply to us: the copy we have expired on 2025-05-09" in body
    assert "for PRD-2: the copy we have expires on 2027-01-31." in body
    assert body.rstrip().endswith("[Your name]") and "None" not in body

    subject, body = draft_email("Acme GmbH", items, "es")
    assert subject == "Documentos pendientes de Acme GmbH"
    assert "- Declaración de origen del proveedor para PRD-1 Motor: no consta" in body
    assert "la versión que tenemos venció el 2025-05-09" in body
    assert body.rstrip().endswith("[Su nombre]")


# ---------------------------------------------------------------- with the demo data


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def _url(ws, path):
    return f"/api/v1/workspaces/{ws.id}/{path}"


def _by_key(items):
    return {(i["supplier_code"], i["product_sku"], i["doc_type"]): i for i in items}


def _items_on(client, ws, day):
    return _by_key(client.get(_url(ws, "checklist"), params={"on": day}).json()["items"])


@requires_db
def test_demo_checklist_shows_each_state(client, demo):
    res = client.get(_url(demo, "checklist"), params={"on": "2026-12-07"})
    assert res.status_code == 200, res.text
    body = res.json()
    items = _by_key(body["items"])
    assert {k: i["status"] for k, i in items.items()} == {
        ("S-001", "PRD-1001", "origin_declaration"): "ok",
        ("S-001", "PRD-1002", "origin_declaration"): "missing",
        ("S-002", "PRD-2002", "origin_declaration"): "expired",
        ("S-002", None, "origin_certificate"): "no_end_date",
        ("S-004", "PRD-3001", "origin_declaration"): "ok",
        ("S-003", "PRD-2003", "origin_declaration"): "missing",
        ("S-006", "PRD-5001", "origin_certificate"): "missing",
    }
    assert body["counts"] == {"expired": 1, "missing": 3, "due_soon": 0, "no_end_date": 1, "ok": 2}
    # Worst first.
    assert body["items"][0]["status"] == "expired"
    expired = items[("S-002", "PRD-2002", "origin_declaration")]
    assert expired["document_name"] == "case2_declaration.pdf" and expired["case_id"]
    assert expired["valid_to"] == "2025-05-09" and expired["days_left"] < 0
    # The slash date is ambiguous and nobody checked it yet: the screen says so.
    assert expired["valid_to_checked"] is False
    # The supplier-wide certificate is found through the case 2 documents.
    assert items[("S-002", None, "origin_certificate")]["document_name"] == "case2_certificate.pdf"
    # The overview on the Today page has the same counts.
    overview = client.get(_url(demo, "overview")).json()
    assert set(overview["checklist"]) == set(body["counts"])


@requires_db
def test_due_soon_depends_on_the_day(client, demo):
    items = _items_on(client, demo, "2027-06-01")
    case1 = items[("S-001", "PRD-1001", "origin_declaration")]
    assert case1["status"] == "due_soon" and case1["days_left"] == 29
    items = _items_on(client, demo, "2027-07-01")
    assert items[("S-001", "PRD-1001", "origin_declaration")]["status"] == "expired"


def _valid_to_field(db_session, ws, file_name):
    return db_session.scalar(
        select(DocumentExtraction)
        .join(Document)
        .where(
            Document.workspace_id == ws.id,
            Document.file_name == file_name,
            DocumentExtraction.field_name == "valid_to",
        )
    )


@requires_db
def test_a_reviewers_correction_or_rejection_changes_the_status(client, db_session, demo):
    field = _valid_to_field(db_session, demo, "case2_declaration.pdf")
    key = ("S-002", "PRD-2002", "origin_declaration")

    # The analyst reads 09/05/2025 the other way round and gets a new copy dated 2027.
    res = client.patch(
        _url(demo, f"extractions/{field.id}"), json={"action": "correct", "value": "2027-09-05"}
    )
    assert res.status_code == 200, res.text
    item = _items_on(client, demo, "2026-12-07")[key]
    assert item["status"] == "ok" and item["valid_to"] == "2027-09-05"
    assert item["valid_to_checked"] is True

    res = client.patch(_url(demo, f"extractions/{field.id}"), json={"action": "reject"})
    assert res.status_code == 200, res.text
    item = _items_on(client, demo, "2026-12-07")[key]
    assert item["status"] == "no_end_date" and item["valid_to"] is None


def _supplier(db_session, ws, code):
    return db_session.scalar(
        select(Supplier).where(Supplier.workspace_id == ws.id, Supplier.supplier_code == code)
    )


@requires_db
def test_add_and_remove_a_requirement(client, db_session, demo):
    s7 = _supplier(db_session, demo, "S-007")
    res = client.post(
        _url(demo, "requirements"),
        json={"supplier_id": str(s7.id), "doc_type": "tech_sheet", "note": "  yearly  "},
    )
    assert res.status_code == 201, res.text
    req = res.json()
    assert req["product_id"] is None and req["note"] == "yearly"
    items = _by_key(client.get(_url(demo, "checklist")).json()["items"])
    assert items[("S-007", None, "tech_sheet")]["status"] == "missing"

    # Same supplier-wide item again: refused, in the asked language.
    again = client.post(
        _url(demo, "requirements"),
        json={"supplier_id": str(s7.id), "doc_type": "tech_sheet"},
        headers={"Accept-Language": "es"},
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "requirement_exists"
    assert again.json()["error"]["message"] == "Este documento ya está en la lista."

    res = client.delete(_url(demo, f"requirements/{req['id']}"))
    assert res.status_code == 204
    assert ("S-007", None, "tech_sheet") not in _by_key(
        client.get(_url(demo, "checklist")).json()["items"]
    )
    assert client.delete(_url(demo, f"requirements/{req['id']}")).status_code == 404
    actions = db_session.scalars(
        select(AuditLog.action).where(
            AuditLog.workspace_id == demo.id, AuditLog.entity_id == uuid.UUID(req["id"])
        )
    ).all()
    assert sorted(actions) == ["requirement.add", "requirement.remove"]


@requires_db
def test_requirement_input_is_checked(client, db_session, demo):
    other = Workspace(name=f"other-{uuid.uuid4()}", is_demo=True)
    db_session.add(other)
    db_session.commit()
    s1 = _supplier(db_session, demo, "S-001")
    # A supplier from another workspace is not found.
    res = client.post(
        _url(other, "requirements"), json={"supplier_id": str(s1.id), "doc_type": "bom"}
    )
    assert res.status_code == 404
    res = client.post(
        _url(demo, "requirements"), json={"supplier_id": str(s1.id), "doc_type": "passport"}
    )
    assert res.status_code == 422
    res = client.post(
        _url(demo, "requirements"),
        json={"supplier_id": str(s1.id), "product_id": str(uuid.uuid4()), "doc_type": "bom"},
    )
    assert res.status_code == 404


@requires_db
def test_database_refuses_duplicate_supplier_wide_rows(db_session, demo):
    """NULLS NOT DISTINCT: two rows with no product still count as the same item."""
    s2 = _supplier(db_session, demo, "S-002")
    db_session.add(
        DocumentRequirement(
            workspace_id=demo.id,
            supplier_id=s2.id,
            product_id=None,
            doc_type="origin_certificate",
            created_by="tester",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@requires_db
def test_chase_list_groups_by_supplier_with_drafts(client, demo):
    res = client.get(_url(demo, "chase"), params={"on": "2026-12-07"})
    assert res.status_code == 200, res.text
    suppliers = {s["supplier_code"]: s for s in res.json()["suppliers"]}
    # S-004 is all OK; the S-002 certificate has no end date, so only its
    # expired declaration is chased.
    assert set(suppliers) == {"S-001", "S-002", "S-003", "S-006"}
    assert [i["product_sku"] for i in suppliers["S-001"]["items"]] == ["PRD-1002"]
    assert [i["status"] for i in suppliers["S-002"]["items"]] == ["expired"]
    assert "PRD-1002" in suppliers["S-001"]["body"]
    assert "PRD-1001" not in suppliers["S-001"]["body"]
    assert "the copy we have expired on 2025-05-09" in suppliers["S-002"]["body"]
    assert all(s["asked_at"] is None for s in suppliers.values())

    es = client.get(
        _url(demo, "chase"), params={"on": "2026-12-07"}, headers={"Accept-Language": "es"}
    ).json()
    s2 = next(s for s in es["suppliers"] if s["supplier_code"] == "S-002")
    assert s2["subject"].startswith("Documentos pendientes de")
    assert "venció el 2025-05-09" in s2["body"]


@requires_db
def test_mark_requested_records_the_date_and_moves_the_supplier_down(client, db_session, demo):
    s3 = _supplier(db_session, demo, "S-003")
    res = client.post(_url(demo, f"chase/{s3.id}/requested"), params={"on": "2026-12-07"})
    assert res.status_code == 200, res.text
    assert res.json() == {"marked": 1}

    suppliers = client.get(_url(demo, "chase"), params={"on": "2026-12-07"}).json()["suppliers"]
    assert suppliers[-1]["supplier_code"] == "S-003" and suppliers[-1]["asked_at"]
    assert suppliers[-1]["items"][0]["last_requested_at"]
    assert all(s["asked_at"] is None for s in suppliers[:-1])
    audit = db_session.scalars(
        select(AuditLog).where(
            AuditLog.workspace_id == demo.id, AuditLog.action == "requirement.requested"
        )
    ).all()
    assert len(audit) == 1

    # Nothing to ask S-004 for: everything is OK.
    s4 = _supplier(db_session, demo, "S-004")
    res = client.post(_url(demo, f"chase/{s4.id}/requested"), params={"on": "2026-12-07"})
    assert res.status_code == 400 and res.json()["error"]["code"] == "nothing_to_request"


@requires_db
def test_empty_workspace_has_an_empty_checklist(client, workspace):
    body = client.get(_url(workspace, "checklist")).json()
    assert body["items"] == [] and set(body["counts"].values()) == {0}
    assert client.get(_url(workspace, "chase")).json()["suppliers"] == []
