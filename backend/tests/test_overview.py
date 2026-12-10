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
