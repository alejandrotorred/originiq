"""Case period (D-054) and archive / delete (D-055): API, real database (rolled back)."""

import pytest
from sqlalchemy import select

from app.db.models import AuditLog, Document, InvestigationCase
from app.services.demo import load_demo
from tests.conftest import requires_db

pytestmark = requires_db


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def base(ws):
    return f"/api/v1/workspaces/{ws.id}"


def case_id(client, ws, number: int) -> str:
    cases = client.get(f"{base(ws)}/cases").json()
    return next(c["id"] for c in cases if c["title"].startswith(f"Case {number} "))


def audit(db_session, action: str, ws) -> list[AuditLog]:
    """Audit rows of this test's workspace only (the dev database keeps other rows)."""
    query = select(AuditLog).where(AuditLog.action == action, AuditLog.workspace_id == ws.id)
    return list(db_session.scalars(query))


# ---------------------------------------------------------------- period (D-054)


def test_create_case_with_a_period(client, demo):
    res = client.post(
        f"{base(demo)}/cases",
        json={"title": "Q1 review", "period_start": "2026-01-01", "period_end": "2026-03-31"},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert (body["period_start"], body["period_end"]) == ("2026-01-01", "2026-03-31")
    listed = next(c for c in client.get(f"{base(demo)}/cases").json() if c["title"] == "Q1 review")
    assert listed["period_end"] == "2026-03-31"


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [("2026-01-01", None, "period_incomplete"), ("2026-05-01", "2026-04-30", "period_order")],
)
def test_bad_periods_are_refused(client, demo, start, end, code):
    cid = case_id(client, demo, 1)
    res = client.post(
        f"{base(demo)}/cases/{cid}/period", json={"period_start": start, "period_end": end}
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == code


def test_period_error_in_spanish(client, demo):
    cid = case_id(client, demo, 1)
    res = client.post(
        f"{base(demo)}/cases/{cid}/period",
        json={"period_start": "2026-05-01", "period_end": "2026-04-30"},
        headers={"Accept-Language": "es"},
    )
    assert res.json()["error"]["message"] == "El periodo no puede terminar antes de empezar."


def test_set_change_and_clear_period_is_audited(client, demo, db_session):
    cid = case_id(client, demo, 2)
    url = f"{base(demo)}/cases/{cid}/period"
    one_day = {"period_start": "2026-11-02", "period_end": "2026-11-02"}
    assert client.post(url, json=one_day).json()["period_start"] == "2026-11-02"
    res = client.post(url, json={"period_start": None, "period_end": None})
    assert res.json()["period_start"] is None
    rows = audit(db_session, "case.set_period", demo)
    assert len(rows) == 2
    assert rows[0].before == {"period_start": None, "period_end": None}
    assert rows[1].before == {"period_start": "2026-11-02", "period_end": "2026-11-02"}
    # Same period again: no new audit row.
    client.post(url, json={"period_start": None, "period_end": None})
    assert len(audit(db_session, "case.set_period", demo)) == 2


def test_period_is_suggested_from_invoice_dates_never_applied(client, demo):
    cid = case_id(client, demo, 2)
    body = client.get(f"{base(demo)}/cases/{cid}").json()
    # Case 2's invoice is dated 2026-11-02 (the date R006 checks coverage against, D-051).
    assert body["suggested_period_start"] == "2026-11-02"
    assert body["suggested_period_end"] == "2026-11-02"
    assert body["period_start"] is None


def test_today_shows_the_period(client, demo):
    cid = case_id(client, demo, 1)
    client.post(
        f"{base(demo)}/cases/{cid}/period",
        json={"period_start": "2026-01-01", "period_end": "2026-12-31"},
    )
    todo = client.get(f"{base(demo)}/overview").json()["cases_todo"]
    row = next(c for c in todo if c["id"] == cid)
    assert (row["period_start"], row["period_end"]) == ("2026-01-01", "2026-12-31")


# ---------------------------------------------------------------- archive (D-055)


def test_archive_hides_case_from_list_and_today_and_restore_brings_it_back(
    client, demo, db_session
):
    cid = case_id(client, demo, 2)
    res = client.post(f"{base(demo)}/cases/{cid}/archive")
    assert res.status_code == 200
    assert res.json()["archived_at"] is not None
    assert res.json()["archived_by"]

    assert cid not in [c["id"] for c in client.get(f"{base(demo)}/cases").json()]
    with_archived = client.get(f"{base(demo)}/cases", params={"archived": "true"}).json()
    assert next(c for c in with_archived if c["id"] == cid)["archived_at"] is not None
    overview = client.get(f"{base(demo)}/overview").json()
    assert cid not in [c["id"] for c in overview["cases_todo"]]
    assert overview["cases"] == 2
    assert all(d["case_id"] != cid for d in overview["documents_todo"])
    # Still opens from a link, with everything inside it.
    assert client.get(f"{base(demo)}/cases/{cid}").json()["documents"]

    res = client.post(f"{base(demo)}/cases/{cid}/restore")
    assert res.json()["archived_at"] is None
    assert cid in [c["id"] for c in client.get(f"{base(demo)}/cases").json()]
    assert [len(audit(db_session, a, demo)) for a in ("case.archive", "case.restore")] == [1, 1]


def test_archive_twice_records_once(client, demo, db_session):
    cid = case_id(client, demo, 1)
    client.post(f"{base(demo)}/cases/{cid}/archive")
    client.post(f"{base(demo)}/cases/{cid}/archive")
    assert len(audit(db_session, "case.archive", demo)) == 1


# ---------------------------------------------------------------- delete (D-055)


def test_delete_case_without_decisions_detaches_documents(client, demo, db_session):
    cid = case_id(client, demo, 1)
    client.post(f"{base(demo)}/cases/{cid}/analyze")
    detail = client.get(f"{base(demo)}/cases/{cid}").json()
    assert detail["can_delete"] is True
    doc_ids = [d["id"] for d in detail["documents"]]

    res = client.post(f"{base(demo)}/cases/{cid}/delete", json={"confirm_title": "wrong"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "case_title_mismatch"

    res = client.post(f"{base(demo)}/cases/{cid}/delete", json={"confirm_title": detail["title"]})
    assert res.status_code == 204
    assert client.get(f"{base(demo)}/cases/{cid}").status_code == 404
    db_session.expire_all()
    assert db_session.get(InvestigationCase, cid) is None
    docs = db_session.scalars(select(Document).where(Document.id.in_(doc_ids))).all()
    assert len(docs) == len(doc_ids) and all(d.case_id is None for d in docs)
    (row,) = audit(db_session, "case.delete", demo)
    assert row.before["title"] == detail["title"]
    assert row.before["supplier_code"] == "S-001"
    assert sorted(row.before["documents_detached"]) == sorted(doc_ids)


def test_case_with_a_flag_decision_cannot_be_deleted(client, demo):
    cid = case_id(client, demo, 2)
    flags = client.post(f"{base(demo)}/cases/{cid}/analyze").json()["case"]["flags"]
    client.post(
        f"{base(demo)}/flags/{flags[0]['id']}/decision",
        json={"decision": "needs_info", "note": "ask the supplier"},
    )
    detail = client.get(f"{base(demo)}/cases/{cid}").json()
    assert detail["can_delete"] is False
    res = client.post(f"{base(demo)}/cases/{cid}/delete", json={"confirm_title": detail["title"]})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "case_has_decisions"
    assert client.get(f"{base(demo)}/cases/{cid}").status_code == 200


def test_database_refuses_delete_when_a_decision_slips_in_after_the_check(
    client, demo, db_session, monkeypatch
):
    """Race: a decision is written between the app's check and the delete. The RESTRICT
    foreign key makes the database refuse, so the decision and the case survive."""
    from app.services import cases as case_service

    cid = case_id(client, demo, 2)
    flags = client.post(f"{base(demo)}/cases/{cid}/analyze").json()["case"]["flags"]
    client.post(f"{base(demo)}/flags/{flags[0]['id']}/decision", json={"decision": "accept"})
    title = client.get(f"{base(demo)}/cases/{cid}").json()["title"]
    monkeypatch.setattr(case_service, "decision_count", lambda session, case: 0)  # check passes

    res = client.post(f"{base(demo)}/cases/{cid}/delete", json={"confirm_title": title})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "case_has_decisions"
    monkeypatch.undo()
    detail = client.get(f"{base(demo)}/cases/{cid}").json()
    assert detail["documents"] and detail["can_delete"] is False
    assert audit(db_session, "case.delete", demo) == []
