"""Golden test (each demo case yields exactly its expected flags), flag trace, decisions."""

import uuid
from datetime import date

import pytest
from sqlalchemy import select

from app.db.models import (
    AuditLog,
    InvestigationCase,
    ReviewDecision,
    RuleDefinition,
    Workspace,
)
from app.services.demo import CASE3_BEFORE_REVIEW, EXPECTED_FLAGS, load_demo
from tests.conftest import requires_db

pytestmark = requires_db

# The answer key for the scripted demo (data/demo/README.md, decisions D-025..D-027).
# Case 3 is checked after the scripted review step: "P.R. China" corrected to China.
GOLDEN = EXPECTED_FLAGS


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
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


def open_rules(case: dict) -> set[str]:
    return {f["rule_id"] for f in case["flags"] if f["status"] == "open"}


def correct_china(client, ws, case: dict) -> None:
    (pending,) = case["needs_review"]
    res = client.patch(
        f"{base(ws)}/extractions/{pending['extraction_id']}",
        json={"action": "correct", "value": "China"},
    )
    assert res.status_code == 200


def test_golden_cases_yield_exactly_their_expected_flags(client, demo):
    for number in (1, 2):
        assert open_rules(analyze(client, demo, number)["case"]) == GOLDEN[number], number
    case3 = analyze(client, demo, 3)["case"]
    correct_china(client, demo, case3)
    assert open_rules(analyze(client, demo, 3)["case"]) == GOLDEN[3]


def test_case3_before_review_asks_for_the_review_first(client, demo):
    result = analyze(client, demo, 3)
    assert open_rules(result["case"]) == CASE3_BEFORE_REVIEW
    r009 = next(f for f in result["case"]["flags"] if f["rule_id"] == "R009")
    assert r009["inputs"]["field"] == "declared_origin"

    correct_china(client, demo, result["case"])
    again = analyze(client, demo, 3)
    assert (again["new_flags"], again["resolved_flags"]) == (1, 2)  # R002 new; R008, R009 gone
    resolved = {f["rule_id"] for f in again["case"]["flags"] if f["status"] == "resolved"}
    assert resolved == {"R008", "R009"}


def test_every_flag_traces_to_its_sources(client, demo):
    """AC6: every flag has evidence; document evidence has the document, page and text."""
    flags = [f for n in (1, 2, 3) for f in analyze(client, demo, n)["case"]["flags"]]
    assert flags
    for flag in flags:
        assert flag["rule_version"] and flag["evidence"], flag["rule_id"]
        assert any(ev["document_id"] for ev in flag["evidence"]) or flag["rule_id"] == "R003"
        for ev in flag["evidence"]:
            if ev["document_id"]:
                assert ev["page"] >= 1 and ev["label"].endswith(f"page {ev['page']}")
            if ev["extraction_id"]:
                assert ev["span_end"] > ev["span_start"] and ev["excerpt"]


def test_r003_points_at_your_records_and_the_documents(client, demo):
    case = analyze(client, demo, 2)["case"]
    r003 = next(f for f in case["flags"] if f["rule_id"] == "R003")
    labels = [ev["label"] for ev in r003["evidence"]]
    assert labels[0].startswith("products.xlsx · row ")
    assert labels[1] == "suppliers.csv · row 3"
    assert {"case2_certificate.pdf · page 1", "case2_declaration.pdf · page 1"} <= set(labels)


def test_dimensions_show_their_inputs(client, demo):
    case = analyze(client, demo, 2)["case"]
    dims = {d["key"]: d for d in case["dimensions"]}
    assert list(dims) == [
        "evidence_completeness",
        "data_consistency",
        "supplier_identity",
        "document_freshness",
        "origin_conflict",
    ]
    assert dims["evidence_completeness"]["inputs"]["missing"] == ["tech_sheet", "bom"]
    assert dims["data_consistency"]["status"] == "bad"  # R004 is high severity
    states = {d["file_name"]: d["state"] for d in dims["document_freshness"]["inputs"]["documents"]}
    # D-051: the declaration (2024-05-10 to 2025-05-09) does not cover the invoice of 2026-11-02.
    assert states == {"case2_certificate.pdf": "current", "case2_declaration.pdf": "not_covering"}
    assert dims["origin_conflict"]["inputs"]["recorded"] == "IE"


def test_decisions_are_recorded_audited_and_kept_on_reanalysis(client, demo, db_session):
    case = analyze(client, demo, 2)["case"]
    r006 = next(f for f in case["flags"] if f["rule_id"] == "R006")
    url = f"{base(demo)}/flags/{r006['id']}/decision"

    res = client.post(url, json={"decision": "dismiss"})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "note_required"

    res = client.post(url, json={"decision": "needs_info", "note": "Asked supplier for a new one"})
    assert res.json()["review_status"] == "needs_info"
    res = client.post(url, json={"decision": "accept"})
    body = res.json()
    assert body["review_status"] == "accepted"
    assert [d["decision"] for d in body["decisions"]] == ["needs_info", "accept"]

    audit = db_session.scalars(
        select(AuditLog.action).where(AuditLog.entity_id == uuid.UUID(r006["id"]))
    ).all()
    assert sorted(audit) == ["flag.accept", "flag.needs_info"]
    assert db_session.scalar(select(ReviewDecision).where(ReviewDecision.decision == "accept"))

    again = analyze(client, demo, 2)["case"]
    kept = next(f for f in again["flags"] if f["id"] == r006["id"])
    assert (kept["status"], kept["review_status"]) == ("open", "accepted")


def test_threshold_comes_from_the_rule_table(client, demo, db_session):
    rules = client.get(f"{base(demo)}/rules").json()
    r006 = next(r for r in rules if r["rule_id"] == "R006")
    assert r006["params"] == {"max_age_months": 12, "max_age_months_declaration": 24}
    assert r006["enabled"]

    # A 1-month limit makes the Case 2 certificate (2026-09-15, 2 months old) stale too.
    row = db_session.scalar(
        select(RuleDefinition).where(
            RuleDefinition.workspace_id == demo.id, RuleDefinition.rule_id == "R006"
        )
    )
    row.params = {"max_age_months": 1}
    db_session.commit()
    case = analyze(client, demo, 2)["case"]
    titles = [f["title"] for f in case["flags"] if f["rule_id"] == "R006"]
    assert len(titles) == 2 and any("certificate" in t and "months old" in t for t in titles)

    # A disabled rule's flags are resolved on the next analysis.
    row.enabled = False
    db_session.commit()
    case = analyze(client, demo, 2)["case"]
    assert all(f["status"] == "resolved" for f in case["flags"] if f["rule_id"] == "R006")


def test_case_list_counts_open_flags(client, demo):
    analyze(client, demo, 2)
    case2 = next(
        c for c in client.get(f"{base(demo)}/cases").json() if c["title"].startswith("Case 2")
    )
    # R009 three times: two ambiguous dates plus "valid from", which R006 reads (D-051).
    assert case2["open_flags"] == 7
    assert case2["flags_by_severity"] == {"high": 1, "medium": 2, "low": 3, "info": 1}


def test_flags_of_another_workspace_are_hidden(client, demo, db_session):
    case = analyze(client, demo, 2)["case"]
    other = Workspace(name=f"other-{uuid.uuid4()}")
    db_session.add(other)
    db_session.commit()
    flag_id = case["flags"][0]["id"]
    assert client.get(f"{base(other)}/flags/{flag_id}").status_code == 404
    res = client.post(f"{base(other)}/flags/{flag_id}/decision", json={"decision": "accept"})
    assert res.status_code == 404
    assert client.get(f"{base(demo)}/flags/{flag_id}").status_code == 200


def test_freshness_is_right_before_the_rules_run(client, demo):
    """The dashboard reads the dates itself (same helper as R006), not the flags."""
    detail = client.get(f"{base(demo)}/cases/{case_id(client, demo, 2)}").json()
    assert detail["flags"] == []
    (fresh,) = [d for d in detail["dimensions"] if d["key"] == "document_freshness"]
    states = {d["file_name"]: d["state"] for d in fresh["inputs"]["documents"]}
    assert states["case2_declaration.pdf"] == "not_covering"
    assert fresh["status"] == "bad"


def test_flags_in_spanish_when_asked(client, demo, db_session):
    """D-041: Accept-Language: es gives Spanish flag texts; English stays as saved."""
    english = analyze(client, demo, 3)["case"]
    cid = case_id(client, demo, 3)
    spanish = client.get(f"{base(demo)}/cases/{cid}", headers={"Accept-Language": "es"}).json()
    assert [f["id"] for f in spanish["flags"]] == [f["id"] for f in english["flags"]]
    for en, es in zip(english["flags"], spanish["flags"], strict=True):
        for key in ("title", "explanation", "suggested_action", "rule_name", "rule_description"):
            assert es[key] and es[key] != en[key], (en["rule_id"], key)
            assert "{" not in es[key]
        for ev_en, ev_es in zip(en["evidence"], es["evidence"], strict=True):
            assert ev_es["note"] != ev_en["note"]
            # The file name stays; only "page"/"row" are translated (D-041 part 2).
            assert ev_es["label"].split(" · ")[0] == ev_en["label"].split(" · ")[0]
    r009 = next(f for f in spanish["flags"] if f["rule_id"] == "R009")
    assert r009["title"].startswith("Revisar «")

    rules = client.get(f"{base(demo)}/rules", headers={"Accept-Language": "es"}).json()
    assert rules[0]["name"] == "Falta la declaración de origen"


def test_flags_saved_before_messages_stay_english(client, demo, db_session):
    from app.db.models import RiskFlag

    analyze(client, demo, 1)
    for flag in db_session.scalars(select(RiskFlag)):
        flag.title_msg = flag.explanation_msg = None
        for ev in flag.evidence:
            ev.note_msg = None
    db_session.flush()
    cid = case_id(client, demo, 1)
    english = client.get(f"{base(demo)}/cases/{cid}").json()["flags"]
    spanish = client.get(f"{base(demo)}/cases/{cid}", headers={"Accept-Language": "es"}).json()
    for en, es in zip(english, spanish["flags"], strict=True):
        assert (es["title"], es["explanation"]) == (en["title"], en["explanation"])
        assert es["rule_name"] != en["rule_name"]  # rule texts come from code, not the row


# ---------------------------------------------------------------- decision snapshots (D-046)


def decide(client, ws, flag_id: str, decision: str, note: str | None = None) -> dict:
    res = client.post(
        f"{base(ws)}/flags/{flag_id}/decision", json={"decision": decision, "note": note}
    )
    assert res.status_code == 200, res.text
    return res.json()


def flag_of(case: dict, rule_id: str) -> dict:
    return next(f for f in case["flags"] if f["rule_id"] == rule_id)


def test_a_decision_keeps_what_the_person_saw(client, demo, db_session):
    r003 = flag_of(analyze(client, demo, 2)["case"], "R003")
    decide(client, demo, r003["id"], "accept")
    row = db_session.scalar(
        select(ReviewDecision).where(ReviewDecision.target_id == uuid.UUID(r003["id"]))
    )
    assert row.payload["rule_version"] == r003["rule_version"]
    assert row.payload["inputs"] == r003["inputs"]
    assert [e["label"] for e in row.payload["evidence"]] == [e["label"] for e in r003["evidence"]]


def test_a_decision_on_other_values_reopens_the_flag(client, demo):
    """The review's example: dismissed "China vs X", the document now says another country."""
    case3 = analyze(client, demo, 3)["case"]
    pending = case3["needs_review"][0]["extraction_id"]
    correct_china(client, demo, case3)
    r002 = flag_of(analyze(client, demo, 3)["case"], "R002")
    decide(client, demo, r002["id"], "dismiss", "China is right, checked with the plant")

    # Same values: the decision holds.
    again = flag_of(analyze(client, demo, 3)["case"], "R002")
    assert again["review_status"] == "dismissed"

    # The same field now says Vietnam: R002 still fires, on other values.
    res = client.patch(
        f"{base(demo)}/extractions/{pending}", json={"action": "correct", "value": "Vietnam"}
    )
    assert res.status_code == 200, res.text
    result = analyze(client, demo, 3)
    reopened = flag_of(result["case"], "R002")
    assert reopened["id"] == r002["id"]
    assert (reopened["status"], reopened["review_status"]) == ("open", "unreviewed")
    last = reopened["decisions"][-1]
    assert (last["decision"], last["decided_by"]) == ("reopened", "system")
    assert last["inputs_then"] == r002["inputs"]
    assert [d["decision"] for d in reopened["decisions"]] == ["dismiss", "reopened"]


def test_time_alone_does_not_reopen_a_decision(client, demo, db_session):
    """R006's check date and age move every day; those values are left out of the check."""
    r006 = flag_of(analyze(client, demo, 2)["case"], "R006")
    decide(client, demo, r006["id"], "needs_info", "Asked for a current declaration")
    case = db_session.get(InvestigationCase, uuid.UUID(case_id(client, demo, 2)))
    case.check_date = date(2027, 6, 1)
    db_session.commit()
    again = flag_of(analyze(client, demo, 2)["case"], "R006")
    assert again["review_status"] == "needs_info"


def test_check_date_and_age_are_left_out_of_the_comparison():
    """An "expired" or "stale" R006 flag lists the check date and age; they move daily."""
    from app.services.flags import _comparable

    then = {"valid_to": "2025-05-09", "check_date": "2026-12-01", "age_months": 3}
    now = {"valid_to": "2025-05-09", "check_date": "2027-06-01", "age_months": 9}
    assert _comparable("R006", "2", then) == _comparable("R006", "2", now)
    assert _comparable("R006", "2", then) != _comparable("R006", "2", {**now, "valid_to": "x"})


def test_decisions_saved_before_snapshots_still_hold(client, demo, db_session):
    r003 = flag_of(analyze(client, demo, 2)["case"], "R003")
    decide(client, demo, r003["id"], "accept")
    row = db_session.scalar(
        select(ReviewDecision).where(ReviewDecision.target_id == uuid.UUID(r003["id"]))
    )
    row.payload = None  # as saved before D-046
    db_session.commit()
    assert flag_of(analyze(client, demo, 2)["case"], "R003")["review_status"] == "accepted"


def test_resolved_flags_say_why(client, demo, db_session):
    # Data changed: correcting "P.R. China" removes R008 and R009 in Case 3.
    case3 = analyze(client, demo, 3)["case"]
    correct_china(client, demo, case3)
    case3 = analyze(client, demo, 3)["case"]
    reasons = {f["rule_id"]: f["resolved_reason"] for f in case3["flags"]}
    assert reasons["R008"] == reasons["R009"] == "data_changed"
    assert reasons["R002"] is None  # open

    # Document removed: take the stale certificate out of Case 2.
    case2 = analyze(client, demo, 2)["case"]
    r006 = flag_of(case2, "R006")
    res = client.delete(f"{base(demo)}/cases/{case2['id']}/documents/{r006['document_id']}")
    assert res.status_code == 200, res.text
    case2 = analyze(client, demo, 2)["case"]
    assert flag_of(case2, "R006")["resolved_reason"] == "document_removed"

    # Rule disabled: R003 switched off.
    row = db_session.scalar(
        select(RuleDefinition).where(
            RuleDefinition.workspace_id == demo.id, RuleDefinition.rule_id == "R003"
        )
    )
    row.enabled = False
    db_session.commit()
    case2 = analyze(client, demo, 2)["case"]
    assert flag_of(case2, "R003")["resolved_reason"] == "rule_disabled"

    # Back on: the flag opens again and loses its reason.
    row.enabled = True
    db_session.commit()
    r003 = flag_of(analyze(client, demo, 2)["case"], "R003")
    assert (r003["status"], r003["resolved_reason"]) == ("open", None)


def test_a_new_rule_version_is_its_own_reason():
    from app.db.models import RiskFlag
    from app.rules.definitions import RULES_BY_ID
    from app.services.flags import resolved_reason

    flag = RiskFlag(rule_id="R003", rule_version="0", evidence=[], document_id=None)
    assert resolved_reason(flag, {}, set()) == "rule_changed"
    flag.rule_version = RULES_BY_ID["R003"].version
    assert resolved_reason(flag, {}, set()) == "data_changed"
