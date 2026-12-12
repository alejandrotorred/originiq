"""Workspace overview for the "Today" screen: counts and one next step per case."""

import pytest

from app.services.demo import load_demo
from app.services.overview import next_step
from tests.conftest import requires_db


def test_next_step_follows_the_analyst_workflow():
    base = dict(documents=2, pending_fields=0, pending_matches=0, analysed=True, unreviewed_flags=0)
    assert next_step(**{**base, "documents": 0}) == "add_documents"
    assert next_step(**{**base, "pending_fields": 1}) == "review_fields"
    assert next_step(**{**base, "pending_matches": 1}) == "review_fields"
    assert next_step(**{**base, "analysed": False}) == "analyse"
    assert next_step(**{**base, "unreviewed_flags": 3}) == "review_flags"
    # A flag marked "needs more information" keeps the case waiting, not "ready".
    assert next_step(**{**base, "waiting_flags": 1}) == "waiting_for_info"
    # Unreviewed flags come first: the analyst still has work to do.
    assert next_step(**{**base, "unreviewed_flags": 1, "waiting_flags": 1}) == "review_flags"
    assert next_step(**base) == "report"


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


@requires_db
def test_empty_workspace_has_nothing_to_do(client, workspace):
    res = client.get(f"/api/v1/workspaces/{workspace.id}/overview")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["cases"] == body["documents"] == body["open_flags"] == 0
    assert body["cases_todo"] == [] and body["documents_todo"] == []
    assert body["demo_case_id"] is None  # the home page then links to Cases


@requires_db
def test_demo_overview_counts_and_next_steps(client, demo):
    url = f"/api/v1/workspaces/{demo.id}/overview"
    body = client.get(url).json()
    assert body["cases"] == 3 and body["documents"] == 8
    assert body["suppliers"] > 0 and body["products"] > 0
    steps = {c["title"].split(" ")[1]: c for c in body["cases_todo"]}
    # Case 3 has the unread "P.R. China" field waiting for a person.
    assert steps["3"]["next_step"] == "review_fields"
    assert body["fields_to_review"] >= 1
    assert any(d["pending_fields"] for d in body["documents_todo"])
    # The counts agree with the case list.
    cases = client.get(f"/api/v1/workspaces/{demo.id}/cases").json()
    assert body["open_flags"] == sum(c["open_flags"] for c in cases)

    # After analysing case 2 the rules have run: what waits now is name matches
    # (made by the analysis) or the open flags, never "analyse" again.
    case2 = next(c for c in cases if c["title"].startswith("Case 2 "))
    # The home page's "Open the demo case" button goes to Case 2.
    assert body["demo_case_id"] == case2["id"]
    assert (
        client.post(f"/api/v1/workspaces/{demo.id}/cases/{case2['id']}/analyze").status_code == 200
    )
    after = {c["id"]: c for c in client.get(url).json()["cases_todo"]}
    todo = after[case2["id"]]
    expected = "review_fields" if todo["pending_matches"] else "review_flags"
    assert todo["next_step"] == expected and todo["open_flags"] > 0
    assert after[case2["id"]]["top_severity"] in {"high", "medium", "low", "info"}


@requires_db
def test_case_page_next_step_matches_today(client, demo):
    """The case page's "Next step" box and the Today list use the same rule."""
    base = f"/api/v1/workspaces/{demo.id}"
    cases = client.get(f"{base}/cases").json()
    case2 = next(c for c in cases if c["title"].startswith("Case 2 "))
    client.post(f"{base}/cases/{case2['id']}/analyze")
    today = {c["id"]: c["next_step"] for c in client.get(f"{base}/overview").json()["cases_todo"]}
    assert len(today) == 3
    for case_id, step in today.items():
        assert client.get(f"{base}/cases/{case_id}").json()["next_step"] == step


def decide_everything(client, base, case_id, pick_rule):
    """Do every step a person does on a case, so only the flag decisions are left to test.

    Confirm the document readings, analyse, confirm the name matches, then decide every
    open flag: the rule `pick_rule` chooses gets "needs_info", the others "accept".
    """
    case = client.get(f"{base}/cases/{case_id}").json()
    for doc in case["documents"]:
        for e in client.get(f"{base}/documents/{doc['id']}").json()["extractions"]:
            if e["review_status"] == "pending":
                res = client.patch(f"{base}/extractions/{e['id']}", json={"action": "confirm"})
                assert res.status_code == 200, res.text
    case = client.post(f"{base}/cases/{case_id}/analyze").json()["case"]
    for m in case["matches"]:
        if m["status"] == "pending":
            res = client.post(
                f"{base}/match-candidates/{m['id']}/decision", json={"decision": "confirm"}
            )
            assert res.status_code == 200, res.text
    case = client.get(f"{base}/cases/{case_id}").json()
    rule = pick_rule([f for f in case["flags"] if f["status"] == "open"])
    for f in case["flags"]:
        if f["status"] != "open":
            continue
        decision = "needs_info" if f["rule_id"] == rule else "accept"
        res = client.post(
            f"{base}/flags/{f['id']}/decision", json={"decision": decision, "note": "test"}
        )
        assert res.status_code == 200, res.text
    return rule, client.get(f"{base}/cases/{case_id}").json()


@requires_db
def test_a_flag_waiting_for_information_is_not_ready_for_the_file(client, demo):
    """Bug from the 2026-12-09 practice: needs_info counted as done, Today said "Ready"."""
    base = f"/api/v1/workspaces/{demo.id}"
    cases = client.get(f"{base}/cases").json()
    case2 = next(c for c in cases if c["title"].startswith("Case 2 "))
    rule, detail = decide_everything(client, base, case2["id"], lambda open_: open_[0]["rule_id"])
    assert detail["next_step"] == "waiting_for_info"
    assert detail["waiting_flags"] >= 1 and detail["waiting_rules"] == [rule]
    assert detail["waiting_since"] is not None

    body = client.get(f"{base}/overview").json()
    todo = next(c for c in body["cases_todo"] if c["id"] == case2["id"])
    assert todo["next_step"] == "waiting_for_info"
    assert todo["waiting_rules"] == [rule] and todo["waiting_since"] is not None
    assert todo["supplier_name"]  # Today names who the case waits for
    # Waiting cases sort after cases that still need work, like ready ones.
    steps = [c["next_step"] for c in body["cases_todo"]]
    assert steps.index("waiting_for_info") > max(
        (i for i, s in enumerate(steps) if s not in {"waiting_for_info", "report"}), default=-1
    )

    # Once the answer is in and the flag is accepted, the case is ready for the file.
    waiting = [
        f for f in detail["flags"] if f["status"] == "open" and f["review_status"] == "needs_info"
    ]
    for f in waiting:
        client.post(f"{base}/flags/{f['id']}/decision", json={"decision": "accept", "note": "ok"})
    assert client.get(f"{base}/cases/{case2['id']}").json()["next_step"] == "report"


@requires_db
def test_demo_snapshot_shows_one_real_conflict_from_case_2(client, demo):
    """Home page intro: the first question where the demo case's sources disagree."""
    base = f"/api/v1/workspaces/{demo.id}"
    # Not analysed yet: nothing to show, the home page keeps its three points.
    assert client.get(f"{base}/overview").json()["demo_snapshot"] is None

    case2_id = client.get(f"{base}/overview").json()["demo_case_id"]
    assert client.post(f"{base}/cases/{case2_id}/analyze").status_code == 200
    snap = client.get(f"{base}/overview").json()["demo_snapshot"]
    assert snap["case_id"] == case2_id
    assert snap["question"] == "declared_origin"
    # Documents first (certificate, declaration), your records last.
    assert [(s["doc_type"], s["value"]) for s in snap["sources"]] == [
        ("origin_certificate", "VN"),
        ("origin_declaration", "VN"),
        (None, "IE"),
    ]
    assert snap["sources"][-1]["document_id"] is None
    assert all(s["conflict"] for s in snap["sources"])
    # The flag that explains it: R003 (medium) wins over R008 (info).
    assert snap["flag"]["rule_id"] == "R003" and snap["flag"]["severity"] == "medium"
    assert "IE" in snap["flag"]["title"]

    # The flag title follows the language picked in the app.
    es = client.get(f"{base}/overview", headers={"Accept-Language": "es"}).json()
    assert es["demo_snapshot"]["flag"]["title"] != snap["flag"]["title"]


@requires_db
def test_demo_snapshot_is_none_when_sources_agree(db_session, client, demo):
    """A case where nothing disagrees has no snapshot (never an invented one)."""
    import uuid

    from app.db.models import InvestigationCase
    from app.services.overview import demo_snapshot

    base = f"/api/v1/workspaces/{demo.id}"
    cases = client.get(f"{base}/cases").json()
    case1 = next(c for c in cases if c["title"].startswith("Case 1 "))
    assert client.post(f"{base}/cases/{case1['id']}/analyze").status_code == 200
    case = db_session.get(InvestigationCase, uuid.UUID(case1["id"]))
    assert demo_snapshot(db_session, case, open_flags=[]) is None
