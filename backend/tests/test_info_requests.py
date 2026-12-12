"""Questions for the supplier from "needs more information" flags (D-057)."""

import uuid

import pytest
from sqlalchemy import select

from app.db.models import AuditLog, RiskFlag
from app.i18n import Msg
from app.services.checklist import draft_email
from app.services.demo import load_demo
from app.services.info_requests import InfoRequest, request_line
from tests.conftest import requires_db
from tests.test_overview import decide_everything

PRODUCT = "PX-5001 Hydraulic hose"


def flag(rule_id: str, **inputs) -> RiskFlag:
    return RiskFlag(rule_id=rule_id, inputs=inputs)


def test_r005_asks_for_a_cross_reference_table():
    """The owner's own example from the practice."""
    line = request_line(flag("R005", part_number="KH-2SN-08-0800"), PRODUCT, "cert.pdf")
    assert line.render("en") == (
        "- Please send a cross-reference table confirming that our PX-5001 Hydraulic hose "
        "corresponds to your part number KH-2SN-08-0800."
    )
    assert "tabla de equivalencias" in line.render("es")
    assert "KH-2SN-08-0800" in line.render("es")


def test_every_rule_has_a_line_in_both_languages():
    cases = {
        "R001": {},
        "R002": {"declared_origins": ["DE", "TR"]},
        "R003": {"recorded_origin": "DE"},
        "R004": {"manufacturers": ["Korsvik", "Altamira"]},
        "R005": {"part_number": "KH-1"},
        "R006": {"valid_to": "2025-01-31", "check_date": "2026-12-11"},
        "R007": {"lines": 4, "incomplete": 2},
        "R008": {"ship_from": ["NL"], "declared_origin": "DE"},
        "R009": {"field": "origin", "confidence": "0.4"},
        "R010": {"recorded_origin": "DE", "document_declared_origins": ["CN"]},
        "R011": {"manufacturing_countries": ["CN"], "declared_origin": "DE"},
    }
    for rule, inputs in cases.items():
        line = request_line(flag(rule, **inputs), PRODUCT, "doc.pdf")
        assert line.key.startswith(f"req.{rule}"), rule
        for locale in ("en", "es"):
            text = line.render(locale)
            assert text.startswith("- ") and "{" not in text, (rule, locale, text)
    r006 = request_line(
        flag("R006", valid_from="2025-01-01", valid_to="2025-12-31", invoice_dates=["2026-02-03"]),
        PRODUCT,
        "decl.pdf",
    )
    assert "covers the invoice(s) of 2026-02-03" in r006.render("en")
    r008 = request_line(flag("R008", ship_from=["NL"], declared_origin="DE"), PRODUCT, None)
    assert "ship from NL and the declared origin is DE" in r008.render("en")


def test_missing_values_fall_back_to_a_plain_question():
    """A flag without the value its template needs never prints a blank."""
    line = request_line(flag("R005"), PRODUCT, None)
    assert line.key == "req.other"
    assert line.render("en") == (
        "- For PX-5001 Hydraulic hose: please send more information (our reference: R005)."
    )
    # A document that is gone is "the document"; a case without a product, "our product".
    assert "the document" in request_line(flag("R009"), PRODUCT, None).render("en")
    assert "nuestro producto" in request_line(flag("R001"), Msg("req.no_product"), None).render(
        "es"
    )


def _request(line: Msg) -> InfoRequest:
    return InfoRequest(
        flag_id=uuid.uuid4(),
        case_id=uuid.uuid4(),
        case_title="Case",
        supplier_id=uuid.uuid4(),
        rule_id="R005",
        line=line,
        decided_at=None,
        asked_at=None,
        asked_by=None,
    )


def test_an_email_with_only_questions_has_its_own_subject_and_intro():
    line = Msg("req.R005", product=PRODUCT, part="KH-1")
    subject, body = draft_email("Altamira", [], "en", [_request(line), _request(line)])
    assert subject == "Information needed from Altamira"
    assert "Please help us with the following:" in body
    assert "Please send us the following" not in body  # no document part
    assert body.count("KH-1") == 1  # the same question is asked once


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def _case2(client, base):
    return next(c for c in client.get(f"{base}/cases").json() if c["title"].startswith("Case 2 "))


def _supplier_entry(client, base, supplier_id, locale="en"):
    res = client.get(f"{base}/chase", headers={"Accept-Language": locale})
    assert res.status_code == 200, res.text
    return next((s for s in res.json()["suppliers"] if s["supplier_id"] == supplier_id), None)


@requires_db
def test_needs_info_flag_goes_into_the_supplier_email_and_is_marked_asked(client, demo, db_session):
    base = f"/api/v1/workspaces/{demo.id}"
    case2 = _case2(client, base)
    rule, detail = decide_everything(client, base, case2["id"], lambda f: f[0]["rule_id"])
    supplier_id = detail["supplier"]["id"]
    waiting = next(f for f in detail["flags"] if f["review_status"] == "needs_info")

    # 1. The question is on the chase list, with the flag it comes from, not asked yet.
    entry = _supplier_entry(client, base, supplier_id)
    assert entry is not None
    (question,) = entry["requests"]
    assert question["flag_id"] == waiting["id"] and question["rule_id"] == rule
    assert question["case_title"] == case2["title"] and question["asked_at"] is None
    assert question["line"] in entry["body"]
    assert "test" not in question["line"]  # the reviewer's note is never copied
    assert entry["asked_at"] is None
    es = _supplier_entry(client, base, supplier_id, "es")
    assert es["requests"][0]["line"] in es["body"] and es["requests"][0]["line"] != question["line"]
    overview = client.get(f"{base}/overview").json()
    todo = next(c for c in overview["cases_todo"] if c["id"] == case2["id"])
    assert todo["waiting_asked_at"] is None and todo["supplier_id"] == supplier_id

    # 2. "Mark as asked" records it on the flag, audited.
    res = client.post(f"{base}/chase/{supplier_id}/requested")
    assert res.status_code == 200, res.text
    assert res.json()["marked"] == len(entry["items"]) + 1
    entry = _supplier_entry(client, base, supplier_id)
    assert entry["requests"][0]["asked_at"] is not None and entry["asked_at"] is not None
    flag_now = client.get(f"{base}/flags/{waiting['id']}").json()
    assert flag_now["info_requested_at"] and flag_now["info_requested_by"]
    audit = db_session.scalars(
        select(AuditLog).where(
            AuditLog.workspace_id == demo.id,
            AuditLog.action == "flag.info_requested",
            AuditLog.entity_id == uuid.UUID(waiting["id"]),
        )
    ).all()
    assert len(audit) == 1
    todo = next(
        c for c in client.get(f"{base}/overview").json()["cases_todo"] if c["id"] == case2["id"]
    )
    assert todo["waiting_asked_at"] is not None
    assert client.get(f"{base}/cases/{case2['id']}").json()["waiting_asked_at"] is not None

    # 3. A new "needs info" decision is a new question: not asked yet again.
    client.post(
        f"{base}/flags/{waiting['id']}/decision",
        json={"decision": "needs_info", "note": "still missing"},
    )
    entry = _supplier_entry(client, base, supplier_id)
    assert entry["requests"][0]["asked_at"] is None and entry["asked_at"] is None
    assert client.get(f"{base}/flags/{waiting['id']}").json()["info_requested_at"] is None

    # 4. Once the flag is accepted, the question leaves the email.
    client.post(f"{base}/flags/{waiting['id']}/decision", json={"decision": "accept"})
    entry = _supplier_entry(client, base, supplier_id)
    assert entry is None or entry["requests"] == []


@requires_db
def test_archived_cases_ask_nothing(client, demo):
    base = f"/api/v1/workspaces/{demo.id}"
    case2 = _case2(client, base)
    _, detail = decide_everything(client, base, case2["id"], lambda f: f[0]["rule_id"])
    assert client.post(f"{base}/cases/{case2['id']}/archive").status_code == 200
    entry = _supplier_entry(client, base, detail["supplier"]["id"])
    assert entry is None or entry["requests"] == []
