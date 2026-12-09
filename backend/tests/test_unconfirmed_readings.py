"""D-050: a flag says when it rests on a low-confidence reading nobody has checked.

Review proposal 6 (docs/revision-2026-12-09.md): R006 said "expired on 2025-05-09" while
R009, just below, said "09/05/2025" might be 5 September. The flag is kept, but it now
says which unconfirmed reading it depends on and links to it.
"""

import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.rules.base import CaseFacts, DocFact, FieldFact, Place
from app.rules.definitions import RULES_BY_ID
from app.services.demo import load_demo
from app.services.flags import run_rules, unconfirmed_readings
from tests.conftest import requires_db

CHECK = date(2026, 12, 1)
THRESHOLD = Decimal("0.80")


def reading(name, value, raw, confidence, status="pending", ext="e1"):
    place = Place("decl.pdf · page 1", document_id="d1", extraction_id=ext, page=1)
    return FieldFact(ext, name, raw, value, Decimal(confidence), status, place)


def expired_doc(*fields):
    return DocFact(id="d1", file_name="decl.pdf", doc_type="origin_declaration", fields=fields)


def r006_finding(facts):
    rule = RULES_BY_ID["R006"]
    (finding,) = rule.check(facts, dict(rule.default_params))
    return rule, finding


def test_an_unsure_unchecked_date_is_named():
    facts = CaseFacts(
        CHECK, documents=(expired_doc(reading("valid_to", "2025-05-09", "09/05/2025", "0.70")),)
    )
    rule, finding = r006_finding(facts)
    (item,) = unconfirmed_readings(rule, finding, facts, THRESHOLD)
    assert item == {
        "extraction_id": "e1",
        "document_id": "d1",
        "field": "valid_to",
        "raw_value": "09/05/2025",
        "read_as": "2025-05-09",
        "confidence": "0.70",
        "label": "decl.pdf · page 1",
    }


@pytest.mark.parametrize(
    ("confidence", "status"),
    [
        ("0.95", "pending"),  # read with confidence: nothing to warn about
        ("0.80", "pending"),  # at the threshold counts as sure, same as R009
        ("0.70", "confirmed"),  # a person checked it
        ("0.70", "corrected"),  # a person corrected it
    ],
)
def test_sure_or_checked_readings_are_not_named(confidence, status):
    facts = CaseFacts(
        CHECK,
        documents=(
            expired_doc(reading("valid_to", "2025-05-09", "09/05/2025", confidence, status)),
        ),
    )
    rule, finding = r006_finding(facts)
    assert unconfirmed_readings(rule, finding, facts, THRESHOLD) == []


def test_r009_itself_is_not_marked():
    """R009 is the flag that asks for the check; marking it too would say it twice."""
    facts = CaseFacts(
        CHECK, documents=(expired_doc(reading("valid_to", "2025-05-09", "09/05/2025", "0.70")),)
    )
    found = {r.rule_id: (r, f) for r, f in run_rules(facts, {})}
    assert set(found) == {"R001", "R006", "R009"}
    rule, finding = found["R009"]
    assert unconfirmed_readings(rule, finding, facts, THRESHOLD) == []


def test_master_data_evidence_is_never_named():
    rule, finding = r006_finding(
        CaseFacts(
            CHECK, documents=(expired_doc(reading("valid_to", "2025-05-09", "09/05/2025", "0.95")),)
        )
    )
    # A finding whose evidence has no document reading at all.
    finding.evidence = [
        type(finding.evidence[0])(Place("suppliers.csv · row 2"), finding.evidence[0].note)
    ]
    facts = CaseFacts(CHECK)
    assert unconfirmed_readings(rule, finding, facts, THRESHOLD) == []


# ---------------------------------------------------------------- end to end (demo Case 2)


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def _case2(client, ws, headers=None):
    base = f"/api/v1/workspaces/{ws.id}"
    cid = next(
        c["id"] for c in client.get(f"{base}/cases").json() if c["title"].startswith("Case 2 ")
    )
    res = client.post(f"{base}/cases/{cid}/analyze")
    assert res.status_code == 200, res.text
    return base, cid, client.get(f"{base}/cases/{cid}", headers=headers or {}).json()


def _flag(case, rule_id):
    return next(f for f in case["flags"] if f["rule_id"] == rule_id)


@requires_db
def test_case2_expiry_says_it_rests_on_the_unsure_date(client, demo):
    base, cid, case = _case2(client, demo)
    r006 = _flag(case, "R006")
    # R006 v2 (D-051) rests on the declaration's period: both of its dates are unsure.
    # The invoice date it compares with was read with confidence, so it is not named.
    readings = r006["unconfirmed_readings"]
    assert [r["field"] for r in readings] == ["valid_from", "valid_to"]
    assert [r["field_label"] for r in readings] == ["valid from", "valid to"]
    item = readings[1]
    r009_fields = {
        f["evidence"][0]["extraction_id"] for f in case["flags"] if f["rule_id"] == "R009"
    }
    assert {r["extraction_id"] for r in readings} <= r009_fields
    assert uuid.UUID(item["document_id"]) and Decimal(item["confidence"]) < THRESHOLD
    assert all(not f["unconfirmed_readings"] for f in case["flags"] if f["rule_id"] == "R009")
    # Flags that rest only on sure or master-data values say nothing.
    assert _flag(case, "R003")["unconfirmed_readings"] == []

    report = client.get(f"{base}/cases/{cid}/report").text
    assert "Depends on a reading nobody has confirmed yet" in report
    assert f"“{item['raw_value']}” (valid to" in report


@requires_db
def test_case2_in_spanish(client, demo):
    base, cid, case = _case2(client, demo, {"Accept-Language": "es"})
    item = _flag(case, "R006")["unconfirmed_readings"][1]
    assert item["field_label"] == "válido hasta"
    assert "· página " in item["label"]
    report = client.get(f"{base}/cases/{cid}/report", headers={"Accept-Language": "es"}).text
    assert "Depende de una lectura que nadie ha confirmado todavía" in report


@requires_db
def test_confirming_the_dates_clears_the_note_and_keeps_the_decision(client, demo):
    """Confirming keeps the same values, so a decision on R006 still holds (D-046)."""
    base, cid, case = _case2(client, demo)
    r006 = _flag(case, "R006")
    res = client.post(
        f"{base}/flags/{r006['id']}/decision", json={"decision": "needs_info", "note": "asked"}
    )
    assert res.status_code == 200, res.text
    first, ext = (r["extraction_id"] for r in r006["unconfirmed_readings"])
    res = client.patch(f"{base}/extractions/{first}", json={"action": "confirm"})
    assert res.status_code == 200, res.text
    _, _, case = _case2(client, demo)
    assert [r["field"] for r in _flag(case, "R006")["unconfirmed_readings"]] == ["valid_to"]
    res = client.patch(f"{base}/extractions/{ext}", json={"action": "confirm"})
    assert res.status_code == 200, res.text
    _, _, case = _case2(client, demo)
    again = _flag(case, "R006")
    assert again["unconfirmed_readings"] == []
    assert again["review_status"] == "needs_info"
    (r009,) = [
        f
        for f in case["flags"]
        if f["rule_id"] == "R009" and f["evidence"][0]["extraction_id"] == ext
    ]
    assert r009["status"] == "resolved"
