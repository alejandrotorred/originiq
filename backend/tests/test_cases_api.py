"""Cases, matching and claims end to end: demo data, API, real database (rolled back)."""

import uuid

import pytest
from sqlalchemy import select

from app.db.models import AuditLog, OriginClaim, Workspace
from app.services.demo import load_demo
from tests.conftest import requires_db

pytestmark = requires_db


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    """The demo spreadsheets, 8 PDFs and 3 golden cases, in the test workspace."""
    added = load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    assert added == {"spreadsheets": 2, "documents": 8, "cases": 3, "requirements": 7}
    return workspace


def base(ws):
    return f"/api/v1/workspaces/{ws.id}"


def case_id(client, ws, number: int) -> str:
    cases = client.get(f"{base(ws)}/cases").json()
    return next(c["id"] for c in cases if c["title"].startswith(f"Case {number} "))


def analyze(client, ws, number: int) -> dict:
    res = client.post(f"{base(ws)}/cases/{case_id(client, ws, number)}/analyze")
    assert res.status_code == 200, res.text
    return res.json()


def claims_by_type(case: dict) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for c in case["claims"]:
        out.setdefault(c["claim_type"], set()).add(c["value"])
    return out


# ---------------------------------------------------------------- demo + cases


def test_demo_loader_is_safe_to_run_twice(demo, db_session, upload_dir):
    assert load_demo(db_session, demo, "tester@demo.invalid", upload_dir) == {
        "spreadsheets": 0,
        "documents": 0,
        "cases": 0,
        "requirements": 0,
    }


def test_case_list_shows_subject_and_documents(client, demo):
    cases = client.get(f"{base(demo)}/cases").json()
    assert [c["title"][:6] for c in cases] == ["Case 1", "Case 2", "Case 3"]
    case2 = cases[1]
    assert (case2["supplier"]["supplier_code"], case2["product"]["sku"]) == ("S-002", "PRD-2002")
    assert case2["document_count"] == 3
    assert (case2["pending_matches"], case2["claim_count"]) == (0, 0)  # not analysed yet


def test_create_case_checks_the_workspace(client, demo, db_session):
    other = Workspace(name=f"other-{uuid.uuid4()}")
    db_session.add(other)
    db_session.commit()
    supplier_id = client.get(f"{base(demo)}/cases").json()[0]["supplier"]["id"]
    res = client.post(f"{base(other)}/cases", json={"title": "x", "supplier_id": supplier_id})
    assert res.status_code == 404
    ok = client.post(f"{base(demo)}/cases", json={"title": "New case", "supplier_id": supplier_id})
    assert ok.status_code == 201
    assert ok.json()["supplier"]["supplier_code"] == "S-001"


def test_attach_and_detach_documents(client, demo, golden_pdf):
    new_case = client.post(f"{base(demo)}/cases", json={"title": "Empty"}).json()
    doc = client.post(
        f"{base(demo)}/documents",
        files={"file": ("x.pdf", golden_pdf("case1_invoice.pdf"))},
    ).json()
    # case1_invoice.pdf already belongs to Case 1.
    res = client.post(
        f"{base(demo)}/cases/{new_case['id']}/documents", json={"document_id": doc["id"]}
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "already_in_case"

    case1 = case_id(client, demo, 1)
    res = client.delete(f"{base(demo)}/cases/{case1}/documents/{doc['id']}")
    assert [d["file_name"] for d in res.json()["documents"]] == ["case1_declaration.pdf"]
    res = client.post(
        f"{base(demo)}/cases/{new_case['id']}/documents", json={"document_id": doc["id"]}
    )
    assert [d["id"] for d in res.json()["documents"]] == [doc["id"]]


def test_cases_of_another_workspace_are_hidden(client, demo, db_session):
    other = Workspace(name=f"other-{uuid.uuid4()}")
    db_session.add(other)
    db_session.commit()
    cid = case_id(client, demo, 1)
    assert client.get(f"{base(other)}/cases/{cid}").status_code == 404
    assert client.post(f"{base(other)}/cases/{cid}/analyze").status_code == 404


# ---------------------------------------------------------------- matching


def test_exact_part_number_is_confirmed_automatically_names_wait(client, demo):
    case = analyze(client, demo, 2)["case"]
    parts = [m for m in case["matches"] if m["mention_field"] == "part_number"]
    assert {(m["entity"]["code"], m["method"], m["status"], m["decided_by"]) for m in parts} == {
        ("PRD-2002", "exact_id", "confirmed", "system")
    }
    names = [m for m in case["matches"] if m["entity_type"] == "supplier"]
    assert names and all(m["status"] == "pending" for m in names)
    velmora = next(m for m in names if m["mention_text"] == "Velmora Precision Co., Ltd.")
    assert (velmora["entity"]["code"], velmora["method"]) == ("S-003", "normalized_name")
    assert case["unmatched"] == []


def test_near_part_number_is_a_candidate_with_the_difference(client, demo):
    case = analyze(client, demo, 3)["case"]
    near = next(m for m in case["matches"] if m["mention_text"] == "TV-PS4810-B")
    assert (near["entity"]["code"], near["method"], near["status"]) == (
        "PRD-3001",
        "similarity",
        "pending",
    )
    assert near["features"]["difference"] == "document has extra 'B'"


def test_confirm_and_reject_are_audited(client, demo, db_session):
    case = analyze(client, demo, 3)["case"]
    near = next(m for m in case["matches"] if m["mention_text"] == "TV-PS4810-B")
    url = f"{base(demo)}/match-candidates/{near['id']}/decision"
    res = client.post(url, json={"decision": "reject", "note": "Different variant"})
    assert res.status_code == 200
    assert (res.json()["status"], res.json()["note"]) == ("rejected", "Different variant")
    audit = db_session.scalar(select(AuditLog).where(AuditLog.entity_id == uuid.UUID(near["id"])))
    assert audit.action == "match.reject"
    assert audit.before["status"] == "pending"

    detail = client.get(f"{base(demo)}/cases/{case['id']}").json()
    assert [u["raw_value"] for u in detail["unmatched"]] == ["TV-PS4810-B"]

    res = client.post(url, json={"decision": "confirm"})
    assert res.json()["status"] == "confirmed"


def test_re_analysing_keeps_decisions(client, demo):
    case = analyze(client, demo, 2)["case"]
    pending = next(m for m in case["matches"] if m["status"] == "pending")
    client.post(
        f"{base(demo)}/match-candidates/{pending['id']}/decision", json={"decision": "confirm"}
    )
    again = analyze(client, demo, 2)
    assert again["new_candidates"] == 0
    kept = next(m for m in again["case"]["matches"] if m["id"] == pending["id"])
    assert kept["status"] == "confirmed"


# ---------------------------------------------------------------- claims (AC for Stage 4)


def test_case2_shows_hq_ship_from_manufacturing_and_declared_separately(client, demo):
    result = analyze(client, demo, 2)
    case = result["case"]
    by_type = claims_by_type(case)
    assert by_type == {
        "hq_country": {"IE"},
        "ship_from_country": {"NL"},
        # VN from the two documents; IE is what the (made-up) ERP recorded: the HQ
        # country copied into the origin field (planted for rule R003).
        "declared_origin": {"VN", "IE"},
        "manufacturer": {"velmora precision", "tessaline trading"},
    }
    # No manufacturing-site evidence at all: shown as missing, never guessed from HQ.
    assert "manufacturing_country" not in by_type
    # The two manufacturer names, plus the ERP origin against each document.
    assert result["contradictions"] == 3

    # Every claim has a source; document claims point at the exact text.
    for claim in case["claims"]:
        source = claim["source"]
        if claim["source_kind"] == "document":
            assert source["page"] == 1 and source["excerpt"] == claim["value_as_printed"]
            assert source["label"].endswith("· page 1")
        elif claim["asserted_by"] == "Product master data":
            assert source["label"].startswith("products.xlsx · row ")
        else:
            assert source["label"] == "suppliers.csv · row 3"
    ship_doc = next(
        c
        for c in case["claims"]
        if c["claim_type"] == "ship_from_country" and c["source_kind"] == "document"
    )
    assert (ship_doc["value_as_printed"], ship_doc["asserted_by"]) == (
        "Rotterdam, Netherlands",
        "Tessaline Trading Ltd",
    )
    assert ship_doc["asserted_on"] == "2026-11-02"


def test_manufacturer_names_contradict_each_other(client, demo):
    case = analyze(client, demo, 2)["case"]
    velmora = next(c for c in case["claims"] if c["value"] == "velmora precision")
    relations = [(e["relation"], e["source"]["label"]) for e in velmora["evidence"]]
    assert relations == [
        ("supports", "case2_certificate.pdf · page 1"),
        ("contradicts", "case2_declaration.pdf · page 1"),
    ]


def test_case3_uncorrected_field_is_listed_not_guessed_then_correction_creates_conflict(
    client, demo
):
    case = analyze(client, demo, 3)["case"]
    assert claims_by_type(case)["declared_origin"] == {"DE"}
    (pending,) = case["needs_review"]
    assert (pending["field_name"], pending["raw_value"]) == ("declared_origin", "P.R. China")

    fix = client.patch(
        f"{base(demo)}/extractions/{pending['extraction_id']}",
        json={"action": "correct", "value": "China"},
    )
    assert fix.status_code == 200
    result = analyze(client, demo, 3)
    assert claims_by_type(result["case"])["declared_origin"] == {"DE", "CN"}
    assert result["case"]["needs_review"] == []
    assert result["contradictions"] == 1
    cn = next(c for c in result["case"]["claims"] if c["value"] == "CN")
    assert [e["relation"] for e in cn["evidence"]] == ["supports", "contradicts"]


def test_case1_is_consistent(client, demo):
    result = analyze(client, demo, 1)
    assert result["contradictions"] == 0
    assert claims_by_type(result["case"]) == {
        "hq_country": {"DE"},
        "ship_from_country": {"DE"},
        "declared_origin": {"DE"},
        "manufacturing_country": {"DE"},
        "manufacturer": {"quorvane components"},
    }


def test_no_claim_can_say_origin_is_established(client, demo, db_session):
    for number in (1, 2, 3):
        analyze(client, demo, number)
    types = set(db_session.scalars(select(OriginClaim.claim_type)))
    assert "established_origin" not in types
    assert all(s == "unreviewed" for s in db_session.scalars(select(OriginClaim.status)))
