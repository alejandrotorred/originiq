"""End-to-end import through the API with the real demo files and a real database."""

import uuid

from sqlalchemy import select

from app.db.models import AuditLog, SourceRecord, Supplier
from tests.conftest import requires_db

pytestmark = requires_db


def upload(client, ws, name, data, kind):
    return client.post(
        f"/api/v1/workspaces/{ws.id}/imports",
        files={"file": (name, data)},
        data={"kind": kind},
    )


def import_file(client, ws, name, data, kind):
    """Upload, accept the suggested mapping, commit. Returns (validated body, commit body)."""
    res = upload(client, ws, name, data, kind)
    assert res.status_code == 201, res.text
    body = res.json()
    url = f"/api/v1/workspaces/{ws.id}/imports/{body['id']}"
    validated = client.post(f"{url}/mapping", json={"mapping": body["mapping"]})
    assert validated.status_code == 200, validated.text
    committed = client.post(f"{url}/commit")
    assert committed.status_code == 200, committed.text
    return validated.json(), committed.json()


def test_upload_returns_columns_suggested_mapping_and_preview(client, workspace, demo_files):
    res = upload(client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers")
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "uploaded"
    assert body["row_count"] == 13
    assert body["mapping"]["legal_name"] == "Legal Name"
    assert body["preview"][0] == {"row": 2, "values": body["preview"][0]["values"]}
    assert body["validation"] is None


def test_full_demo_import_reports_row_errors_and_keeps_provenance(
    client, workspace, demo_files, db_session
):
    validated, committed = import_file(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    )
    v = validated["validation"]
    assert (v["valid_rows"], v["invalid_rows"], v["warning_count"]) == (10, 3, 8)
    errors = {(i["sheet"], i["row"], i["code"]) for i in v["issues"] if i["severity"] == "error"}
    assert errors == {
        ("csv", 13, "duplicate"),
        ("csv", 14, "missing"),
        ("csv", 15, "invalid_country"),
    }
    assert committed == {
        "import_id": validated["id"],
        "created": 10,
        "updated": 0,
        "unchanged": 0,
        "skipped": 3,
    }

    validated, committed = import_file(
        client, workspace, "products.xlsx", demo_files["products.xlsx"], "products"
    )
    v = validated["validation"]
    assert (v["valid_rows"], v["invalid_rows"], v["warning_count"]) == (20, 4, 2)
    assert {i["row"] for i in v["issues"] if i["severity"] == "error"} == {22, 24, 25, 26}
    assert all(i["sheet"] == "Products" for i in v["issues"])
    assert committed["created"] == 20

    # Provenance: the supplier points to the exact file, sheet and row it came from.
    trader = db_session.scalar(
        select(Supplier).where(
            Supplier.workspace_id == workspace.id, Supplier.supplier_code == "S-002"
        )
    )
    assert trader.hq_country == "IE"
    assert trader.role == "trader"
    source = db_session.get(SourceRecord, trader.source_record_id)
    assert source.locator == {"file": "suppliers.csv", "sheet": "csv", "row": 3}
    assert source.raw["HQ Country"] == "Ireland"  # original value kept as given

    audit = db_session.scalars(select(AuditLog).where(AuditLog.workspace_id == workspace.id)).all()
    assert [a.action for a in audit] == ["import.commit", "import.commit"]


def test_commit_twice_is_a_conflict(client, workspace, demo_files):
    validated, _ = import_file(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    )
    res = client.post(f"/api/v1/workspaces/{workspace.id}/imports/{validated['id']}/commit")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "already_committed"


def test_reimporting_the_same_file_changes_nothing(client, workspace, demo_files):
    import_file(client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers")
    validated, committed = import_file(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    )
    v = validated["validation"]
    assert "already_exists" not in {i["code"] for i in v["issues"]}
    assert (v["new_rows"], v["updated_rows"], v["unchanged_rows"]) == (0, 0, 10)
    assert v["changes"] == [] and v["not_in_file"] == []
    assert (committed["created"], committed["updated"], committed["unchanged"]) == (0, 0, 10)


def test_commit_before_mapping_and_bad_mapping_are_rejected(client, workspace, demo_files):
    body = upload(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    ).json()
    url = f"/api/v1/workspaces/{workspace.id}/imports/{body['id']}"
    res = client.post(f"{url}/commit")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "not_validated"

    res = client.post(f"{url}/mapping", json={"mapping": {"legal_name": "Nope"}})
    assert res.status_code == 400
    problems = res.json()["error"]["details"]["problems"]
    assert "Required field 'Supplier code' is not mapped." in problems


def test_bad_file_and_unknown_kind(client, workspace):
    res = upload(client, workspace, "notes.txt", b"hello", "suppliers")
    assert res.status_code == 400
    assert "Only .csv and .xlsx" in res.json()["error"]["message"]
    res = upload(client, workspace, "a.csv", b"a,b\n1,2", "invoices")
    assert res.status_code == 422


def test_imports_are_scoped_to_their_workspace(client, workspace, demo_files, db_session):
    body = upload(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    ).json()
    from app.db.models import Workspace

    other = Workspace(name=f"other-{uuid.uuid4()}")
    db_session.add(other)
    db_session.commit()
    res = client.get(f"/api/v1/workspaces/{other.id}/imports/{body['id']}")
    assert res.status_code == 404
    res = client.get(f"/api/v1/workspaces/{uuid.uuid4()}/imports/{body['id']}")
    assert res.status_code == 404
