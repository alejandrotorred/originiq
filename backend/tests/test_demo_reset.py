"""Flow D: "Reset demo data" reloads the three cases with their known flags."""

from sqlalchemy import func, select

from app.db.models import AuditLog, Document, InvestigationCase, Supplier, Workspace
from app.services.demo import CASE3_BEFORE_REVIEW, EXPECTED_FLAGS
from tests.conftest import requires_db
from tests.test_flags_api import base, open_rules

pytestmark = requires_db


def count(session, model, ws) -> int:
    query = select(func.count()).select_from(model).where(model.workspace_id == ws.id)
    return session.scalar(query)


def cases_by_number(client, ws) -> dict[int, dict]:
    out = {}
    for c in client.get(f"{base(ws)}/cases").json():
        if not c["title"].startswith("Case "):
            continue
        number = int(c["title"].split()[1])
        out[number] = client.get(f"{base(ws)}/cases/{c['id']}").json()
    return out


def test_reset_loads_three_analysed_cases_with_known_flags(client, workspace, upload_dir):
    res = client.post(f"{base(workspace)}/demo/reset")
    assert res.status_code == 200, res.text
    body = res.json()
    assert (body["spreadsheets"], body["documents"], body["cases"]) == (2, 8, 3)
    cases = cases_by_number(client, workspace)
    assert open_rules(cases[1]) == EXPECTED_FLAGS[1]
    assert open_rules(cases[2]) == EXPECTED_FLAGS[2]
    assert open_rules(cases[3]) == CASE3_BEFORE_REVIEW
    # A rule can fire more than once (e.g. on two documents), so count the flags.
    assert body["open_flags"] == sum(
        f["status"] == "open" for c in cases.values() for f in c["flags"]
    )


def test_reset_twice_wipes_changes_and_keeps_the_audit_log(
    client, db_session, workspace, upload_dir
):
    client.post(f"{base(workspace)}/demo/reset")
    # Change something: a new case and a flag decision.
    client.post(f"{base(workspace)}/cases", json={"title": "My extra case"})
    flag = cases_by_number(client, workspace)[2]["flags"][0]
    client.post(f"{base(workspace)}/flags/{flag['id']}/decision", json={"decision": "accept"})
    audit_before = count(db_session, AuditLog, workspace)

    assert client.post(f"{base(workspace)}/demo/reset").status_code == 200
    titles = [c["title"] for c in client.get(f"{base(workspace)}/cases").json()]
    assert len(titles) == 3 and "My extra case" not in titles
    assert all(
        f["review_status"] == "unreviewed" for f in cases_by_number(client, workspace)[2]["flags"]
    )
    assert count(db_session, Supplier, workspace) == 10
    assert count(db_session, Document, workspace) == 8
    assert count(db_session, InvestigationCase, workspace) == 3
    # The audit log only grows: old entries kept, plus one "demo.reset" entry.
    assert count(db_session, AuditLog, workspace) > audit_before
    resets = db_session.scalars(
        select(AuditLog).where(
            AuditLog.workspace_id == workspace.id, AuditLog.action == "demo.reset"
        )
    ).all()
    assert len(resets) == 2


def test_reset_refuses_a_non_demo_workspace(client, db_session, upload_dir):
    real = Workspace(name="real-work", is_demo=False)
    db_session.add(real)
    db_session.commit()
    res = client.post(f"/api/v1/workspaces/{real.id}/demo/reset")
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "not_demo"


def test_reset_leaves_other_workspaces_alone(client, db_session, workspace, upload_dir):
    other = Workspace(name="other-demo", is_demo=True)
    db_session.add(other)
    db_session.commit()
    client.post(f"{base(other)}/demo/reset")
    client.post(f"{base(workspace)}/demo/reset")
    assert count(db_session, InvestigationCase, other) == 3
    assert count(db_session, Document, other) == 8
