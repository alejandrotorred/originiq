"""The analyst's conclusion (D-047): only a person records an origin; the system checks the
record is complete (evidence, agreement, notes), keeps copies of the evidence, and says when
that evidence is gone or the conclusion has expired."""

import uuid
from datetime import date

import pytest
from sqlalchemy import select

from app.db.models import AuditLog, InvestigationCase, ReviewDecision
from app.services.demo import load_demo
from tests.conftest import requires_db
from tests.test_flags_api import analyze, base, case_id

pytestmark = requires_db


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def conclude(client, ws, cid, **body):
    return client.post(f"{base(ws)}/cases/{cid}/conclusion", json=body)


def declared(case: dict) -> list[dict]:
    """Origins declared in the case's documents (not the product record)."""
    return [
        c
        for c in case["claims"]
        if c["claim_type"] == "declared_origin" and c["source_kind"] == "document"
    ]


def open_high(case: dict) -> list[str]:
    return sorted(
        f["rule_id"] for f in case["flags"] if f["status"] == "open" and f["severity"] == "high"
    )


def test_a_person_records_a_conclusion_with_its_evidence(client, demo, db_session):
    case = analyze(client, demo, 1)["case"]
    assert case["conclusions"] == []
    claim = declared(case)[0]
    res = conclude(
        client,
        demo,
        case["id"],
        country=claim["value"],
        origin_kind="non_preferential",
        claim_ids=[claim["id"]],
        valid_until="2030-01-01",
    )
    assert res.status_code == 200, res.text
    (c,) = res.json()["conclusions"]
    assert (c["country"], c["origin_kind"], c["valid_until"]) == (
        claim["value"],
        "non_preferential",
        "2030-01-01",
    )
    assert c["decided_by"] == "tester@demo.invalid" or c["decided_by"]
    assert c["expired"] is False and c["open_high_flags"] == []
    (ev,) = c["evidence"]
    assert (ev["value"], ev["label"], ev["still_in_case"]) == (
        claim["value"],
        claim["source"]["label"],
        True,
    )

    row = db_session.scalar(select(ReviewDecision).where(ReviewDecision.target_type == "case"))
    assert (row.decision, row.target_id) == ("establish_origin", uuid.UUID(case["id"]))
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "case.conclusion"))


def test_country_names_become_codes(client, demo):
    case = analyze(client, demo, 1)["case"]
    claim = declared(case)[0]
    res = conclude(
        client,
        demo,
        case["id"],
        country="Germany",
        origin_kind="non_preferential",
        claim_ids=[claim["id"]],
        note="Checked",
    )
    assert res.status_code == 200, res.text
    assert res.json()["conclusions"][0]["country"] == "DE"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"country": "Atlantis", "origin_kind": "non_preferential"}, "bad_country"),
        ({"country": "DE", "origin_kind": "preferential"}, "framework_required"),
        (
            {"country": "DE", "origin_kind": "non_preferential", "valid_until": "2020-01-01"},
            "valid_until_past",
        ),
    ],
)
def test_incomplete_conclusions_are_refused(client, demo, body, code):
    case = analyze(client, demo, 1)["case"]
    res = conclude(client, demo, case["id"], claim_ids=[declared(case)[0]["id"]], **body)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == code


def test_evidence_must_come_from_this_case(client, demo):
    case = analyze(client, demo, 1)["case"]
    res = conclude(
        client,
        demo,
        case["id"],
        country="DE",
        origin_kind="non_preferential",
        claim_ids=[str(uuid.uuid4())],
    )
    assert res.json()["error"]["code"] == "unknown_evidence"
    res = conclude(
        client, demo, case["id"], country="DE", origin_kind="non_preferential", claim_ids=[]
    )
    assert res.status_code == 422  # at least one piece of evidence


def test_a_note_is_needed_with_open_high_flags(client, demo):
    """Case 2 has a high flag open: the analyst may still conclude, but must say why."""
    case = analyze(client, demo, 2)["case"]
    claim = declared(case)[0]
    body = {
        "country": claim["value"],
        "origin_kind": "non_preferential",
        "claim_ids": [claim["id"]],
    }
    res = conclude(client, demo, case["id"], **body)
    assert res.json()["error"]["code"] == "note_required"
    assert "high-severity flags" in res.json()["error"]["message"]

    res = conclude(client, demo, case["id"], note="ERP to be corrected; plant confirmed", **body)
    assert res.status_code == 200, res.text
    assert open_high(case)  # the demo keeps at least one
    kept = [f["rule_id"] for f in res.json()["conclusions"][0]["open_high_flags"]]
    assert kept == open_high(case)


def test_a_note_is_needed_when_no_evidence_states_the_country(client, demo):
    case = analyze(client, demo, 1)["case"]
    claim = declared(case)[0]
    other = "CN" if claim["value"] != "CN" else "VN"
    body = {"country": other, "origin_kind": "non_preferential", "claim_ids": [claim["id"]]}
    res = conclude(client, demo, case["id"], **body)
    assert res.json()["error"]["code"] == "note_required"
    assert f"none of the chosen evidence states {other}" in res.json()["error"]["message"]


def test_a_new_conclusion_keeps_the_old_one(client, demo):
    case = analyze(client, demo, 1)["case"]
    claim = declared(case)[0]
    body = {"origin_kind": "non_preferential", "claim_ids": [claim["id"]]}
    conclude(client, demo, case["id"], country=claim["value"], **body)
    res = conclude(client, demo, case["id"], country="FR", note="Supplier corrected it", **body)
    countries = [c["country"] for c in res.json()["conclusions"]]
    assert countries == ["FR", claim["value"]]  # newest first


def test_conclusion_says_when_evidence_is_gone_or_expired(client, demo, db_session):
    case = analyze(client, demo, 1)["case"]
    claim = declared(case)[0]
    conclude(
        client,
        demo,
        case["id"],
        country=claim["value"],
        origin_kind="non_preferential",
        claim_ids=[claim["id"]],
        valid_until="2027-01-31",
    )

    # Re-analysis rebuilds the claims with new ids; the same statement still counts.
    again = analyze(client, demo, 1)["case"]
    assert again["conclusions"][0]["evidence"][0]["still_in_case"] is True

    # The document behind it leaves the case: the conclusion says so.
    doc = again["conclusions"][0]["evidence"][0]["document_id"]
    client.delete(f"{base(demo)}/cases/{case['id']}/documents/{doc}")
    gone = analyze(client, demo, 1)["case"]
    assert gone["conclusions"][0]["evidence"][0]["still_in_case"] is False

    # A check date after "valid until": expired.
    row = db_session.get(InvestigationCase, uuid.UUID(case["id"]))
    row.check_date = date(2027, 6, 1)
    db_session.commit()
    detail = client.get(f"{base(demo)}/cases/{case['id']}").json()
    assert detail["conclusions"][0]["expired"] is True


def test_report_shows_the_conclusion_as_the_persons(client, demo):
    case = analyze(client, demo, 2)["case"]
    page = client.get(f"{base(demo)}/cases/{case['id']}/report").text
    assert "No conclusion recorded yet" in page and "No analyst&#x27;s conclusion" in page

    claim = declared(case)[0]
    conclude(
        client,
        demo,
        case["id"],
        country=claim["value"],
        origin_kind="preferential",
        framework="EU-Turkey customs union",
        claim_ids=[claim["id"]],
        note="Plant confirmed",
    )
    page = client.get(f"{base(demo)}/cases/{case['id']}/report").text
    assert "This is the analyst&#x27;s conclusion; OriginIQ did not determine it." in page
    assert "EU-Turkey customs union" in page and "Preferential" in page
    assert f"High-severity flags open when it was recorded: {open_high(case)[0]}" in page

    page_es = client.get(
        f"{base(demo)}/cases/{case['id']}/report", headers={"Accept-Language": "es"}
    ).text
    assert "Conclusión del analista" in page_es


def test_conclusions_of_another_case_stay_apart(client, demo):
    one = analyze(client, demo, 1)["case"]
    two = analyze(client, demo, 2)["case"]
    res = conclude(
        client,
        demo,
        two["id"],
        country="DE",
        origin_kind="non_preferential",
        claim_ids=[declared(one)[0]["id"]],
        note="x",
    )
    assert res.json()["error"]["code"] == "unknown_evidence"
    assert client.get(f"{base(demo)}/cases/{case_id(client, demo, 1)}").json()["conclusions"] == []
