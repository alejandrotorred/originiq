"""Preferential vs non-preferential origin (D-048, review proposal 3).

A statement's kind comes only from words printed on the document. Rules compare
statements of the same kind; "EU" is accepted only as preferential origin.
"""

from datetime import date

import pytest

from app.rules.base import CaseFacts, ClaimFact, Place, comparable, origin_groups
from app.rules.definitions import RULES_BY_ID
from app.services.demo import load_demo
from app.services.doc_extract import (
    HIGH,
    NOT_UNDERSTOOD,
    CorrectionError,
    extract_fields,
    normalize_correction,
)
from app.services.normalize import agreement_key, is_eu, normalize_origin_kind
from tests.conftest import requires_db
from tests.pdf_factory import make_pdf
from tests.test_flags_api import analyze, base, case_id

CHECK = date(2026, 12, 1)
DOC = Place("doc.pdf · page 1", document_id="d1", page=1)
ROW = Place("products.xlsx · row 2", source_record_id="p1")


def origin(value, kind=None, agreement=None, source="document", by="Supplier X"):
    place = DOC if source == "document" else ROW
    return ClaimFact(
        "declared_origin", value, source, by, place, origin_kind=kind, agreement=agreement
    )


def run(rule_id, *claims):
    facts = CaseFacts(check_date=CHECK, claims=tuple(claims))
    rule = RULES_BY_ID[rule_id]
    return rule.check(facts, rule.default_params)


def fields(*lines):
    return {f.field_name: f for f in extract_fields(["\n".join(lines)])}


# ---------------------------------------------------------------- words


def test_eu_and_origin_kind_words():
    assert is_eu("EU") and is_eu("European Union") and is_eu("Unión Europea")
    assert not is_eu("Germany") and not is_eu("ES")
    assert normalize_origin_kind("Preferential") == "preferential"
    assert normalize_origin_kind("Non-preferential") == "non_preferential"
    assert normalize_origin_kind("no preferencial") == "non_preferential"
    assert normalize_origin_kind("maybe") is None
    assert agreement_key("EU-Japan EPA") == agreement_key("eu japan  epa") == "eu japan epa"


# ---------------------------------------------------------------- reading PDFs


def test_a_preferential_line_accepts_eu():
    f = fields("Preferential origin: European Union")["declared_origin"]
    assert (f.normalized_value, f.confidence) == ("EU", HIGH)
    assert f.details == {"origin_kind": "preferential"}


def test_a_non_preferential_line_states_its_kind():
    f = fields("Non-preferential origin: Germany")["declared_origin"]
    assert f.normalized_value == "DE"
    assert f.details == {"origin_kind": "non_preferential"}


def test_eu_without_a_stated_kind_is_left_for_review():
    f = fields("Country of origin: EU")["declared_origin"]
    assert f.normalized_value is None and f.confidence == NOT_UNDERSTOOD
    assert "not a country" in str(f.confidence_reason)


def test_eu_is_accepted_when_the_document_says_preferential():
    found = fields("Origin type: Preferential", "Agreement: EU-Japan EPA", "Country of origin: EU")
    assert found["origin_kind"].normalized_value == "preferential"
    assert found["preference_agreement"].normalized_value == "EU-Japan EPA"
    assert (found["declared_origin"].normalized_value, found["declared_origin"].confidence) == (
        "EU",
        HIGH,
    )
    assert "preferential" in str(found["declared_origin"].confidence_reason)


def test_eu_stays_unread_when_the_document_says_non_preferential():
    found = fields("Origin type: Non-preferential", "Country of origin: EU")
    assert found["declared_origin"].normalized_value is None


def test_an_unknown_origin_type_needs_review():
    f = fields("Origin type: maybe")["origin_kind"]
    assert f.normalized_value is None and f.confidence == NOT_UNDERSTOOD


def test_corrections_accept_eu_only_for_preferential_statements():
    with pytest.raises(CorrectionError, match="EU is only valid"):
        normalize_correction("declared_origin", "EU")
    assert normalize_correction("declared_origin", "European Union", preferential=True) == "EU"
    assert normalize_correction("declared_origin", "Germany", preferential=True) == "DE"
    assert normalize_correction("origin_kind", "Non preferential") == "non_preferential"
    with pytest.raises(CorrectionError, match="preferential or non-preferential"):
        normalize_correction("origin_kind", "sometimes")


# ---------------------------------------------------------------- grouping


def test_groups_keep_kinds_and_agreements_apart():
    de, eu_jp = origin("DE", "not_stated"), origin("EU", "preferential", "EU-Japan EPA")
    eu_uk = origin("EU", "preferential", "EU-UK TCA")
    unnamed = origin("TR", "preferential")
    groups = origin_groups([de, eu_jp, eu_uk, unnamed])
    assert groups == {
        "non_preferential": [de],
        "preferential:eu japan epa": [eu_jp, unnamed],
        "preferential:eu uk tca": [eu_uk, unnamed],
    }
    assert not comparable(de, eu_jp)
    assert comparable(de, origin("CN", "non_preferential"))
    assert not comparable(eu_jp, eu_uk)
    assert comparable(eu_jp, unnamed)


# ---------------------------------------------------------------- rules


def test_r002_does_not_compare_made_in_with_preferential():
    assert (
        run("R002", origin("DE", "not_stated"), origin("EU", "preferential", "EU-Japan EPA")) == []
    )


def test_r002_still_compares_plain_statements_with_the_same_key():
    (finding,) = run("R002", origin("DE", "not_stated"), origin("CN", "non_preferential"))
    assert finding.key == "case"
    assert finding.inputs == {"declared_origins": ["CN", "DE"]}


def test_r002_compares_preferential_statements_under_one_agreement():
    a = origin("EU", "preferential", "EU-Japan EPA", by="Supplier X")
    b = origin("TR", "preferential", "eu-japan epa", by="Supplier Y")
    (finding,) = run("R002", a, b, origin("DE", "not_stated"))
    assert finding.key == "pref:eu japan epa"
    assert finding.inputs["origin_kind"] == "preferential"
    assert "under EU-Japan EPA" in str(finding.explanation)
    notes = [str(e.note) for e in finding.evidence]
    assert notes[0] == "Supplier X declares preferential origin EU (EU-Japan EPA)"
    assert notes[1] == "Supplier Y declares preferential origin TR (eu-japan epa)"
    assert finding.explanation.render("es").startswith("2 declaraciones de origen preferencial")


def test_r002_different_agreements_are_different_questions():
    a = origin("EU", "preferential", "EU-Japan EPA")
    b = origin("TR", "preferential", "EU-Turkey customs union")
    assert run("R002", a, b) == []


def test_r010_ignores_preferential_statements():
    recorded = origin("DE", "not_stated", source="master_data", by="Product master data")
    # Only a preferential statement: nothing to compare the "made in" record with.
    assert run("R010", recorded, origin("EU", "preferential", "EU-Japan EPA")) == []
    # A plain statement that differs still fires; the preferential one is not listed.
    (finding,) = run(
        "R010", recorded, origin("EU", "preferential"), origin("CN", "non_preferential")
    )
    assert finding.inputs["document_declared_origins"] == ["CN"]
    assert len(finding.evidence) == 2


def test_r003_and_r008_read_only_plain_statements():
    recorded = origin("NL", "not_stated", source="master_data", by="Product master data")
    hq = ClaimFact("hq_country", "NL", "master_data", "Supplier master data", ROW)
    (r003,) = run("R003", recorded, hq, origin("EU", "preferential"), origin("CN", None))
    assert r003.inputs["document_declared_origins"] == ["CN"]

    ship = ClaimFact("ship_from_country", "NL", "document", "Supplier X", DOC)
    # Preferential "EU" is not a country, so it is not compared with ship-from.
    assert run("R008", ship, origin("EU", "preferential")) == []
    (r008,) = run("R008", ship, origin("EU", "preferential"), origin("DE", "not_stated"))
    assert r008.inputs == {"ship_from": ["NL"], "declared_origin": "DE"}


def test_rules_that_changed_have_a_new_version():
    for rule_id in ("R002", "R003", "R008", "R010"):
        assert RULES_BY_ID[rule_id].version == "2"


# ---------------------------------------------------------------- end to end

PREFERENTIAL_DECLARATION = [
    "LONG-TERM SUPPLIER DECLARATION OF ORIGIN",
    "Declaration number: LTD-2026-77",
    "Origin type: Preferential",
    "Agreement: EU-Japan EPA",
    "Country of origin: European Union",
]


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def add_document(client, ws, cid, lines, name="pref.pdf"):
    res = client.post(f"{base(ws)}/documents", files={"file": (name, make_pdf([lines]))}, data={})
    assert res.status_code in (200, 201), res.text
    document = res.json()
    res = client.post(f"{base(ws)}/cases/{cid}/documents", json={"document_id": document["id"]})
    assert res.status_code == 200, res.text
    return document


@requires_db
def test_a_preferential_eu_statement_sits_next_to_made_in_without_a_conflict(client, demo):
    before = analyze(client, demo, 1)["case"]
    open_before = {f["rule_id"] for f in before["flags"] if f["status"] == "open"}
    cid = case_id(client, demo, 1)
    add_document(client, demo, cid, PREFERENTIAL_DECLARATION)
    case = analyze(client, demo, 1)["case"]

    declared = [c for c in case["claims"] if c["claim_type"] == "declared_origin"]
    eu = next(c for c in declared if c["value"] == "EU")
    assert (eu["origin_kind"], eu["preference_agreement"]) == ("preferential", "EU-Japan EPA")
    assert all(ev["relation"] == "supports" for ev in eu["evidence"])
    assert {c["origin_kind"] for c in declared if c is not eu} == {"not_stated"}
    assert {f["rule_id"] for f in case["flags"] if f["status"] == "open"} == open_before

    # The analyst may conclude EU as preferential origin, backed by that statement...
    res = client.post(
        f"{base(demo)}/cases/{cid}/conclusion",
        json={
            "country": "European Union",
            "origin_kind": "preferential",
            "framework": "EU-Japan EPA",
            "claim_ids": [eu["id"]],
        },
    )
    assert res.status_code == 200, res.text
    conclusion = res.json()["conclusions"][0]
    assert conclusion["country"] == "EU"
    assert conclusion["evidence"][0]["origin_kind"] == "preferential"

    # ...but not as non-preferential origin, which is always one country.
    res = client.post(
        f"{base(demo)}/cases/{cid}/conclusion",
        json={"country": "EU", "origin_kind": "non_preferential", "claim_ids": [eu["id"]]},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "eu_not_preferential"

    # A preferential statement does not back a non-preferential conclusion.
    plain = next(c for c in declared if c is not eu)
    res = client.post(
        f"{base(demo)}/cases/{cid}/conclusion",
        json={
            "country": plain["value"],
            "origin_kind": "non_preferential",
            "claim_ids": [eu["id"]],
        },
    )
    assert res.status_code == 422
    assert "as non-preferential origin" in res.json()["error"]["message"]

    report = client.get(f"{base(demo)}/cases/{cid}/report").text
    assert "Preferential · EU-Japan EPA" in report
    assert "different questions" in report


@requires_db
def test_correcting_to_eu_needs_a_preferential_document(client, demo):
    cid = case_id(client, demo, 1)
    plain = add_document(client, demo, cid, ["DECLARATION OF ORIGIN", "Country of origin: EU"])
    field = next(e for e in plain["extractions"] if e["field_name"] == "declared_origin")
    assert field["normalized_value"] is None
    url = f"{base(demo)}/extractions/{field['id']}"
    res = client.patch(url, json={"action": "correct", "value": "EU"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_value"
    res = client.patch(
        url, json={"action": "correct", "value": "EU"}, headers={"Accept-Language": "es"}
    )
    assert (
        res.json()["error"]["message"]
        == "«UE» solo vale para el origen preferencial. Escriba un país."
    )
    res = client.patch(url, json={"action": "correct", "value": "Germany"})
    assert res.status_code == 200, res.text


# ---------------------------------------------------------------- case summary


def test_summary_reports_each_kind_on_its_own_and_checks_eu():
    from app.services.narrative import build_pack, countries_in, template_messages

    facts = CaseFacts(
        check_date=CHECK,
        claims=(
            origin("DE", "not_stated"),
            origin("EU", "preferential", "EU-Japan EPA", by="Supplier Y"),
        ),
    )
    pack = build_pack(facts, [], analyzed=True)
    texts = [str(s["text"]) for s in template_messages(pack)["statements"]]
    assert "One source gives the declared origin: DE." in texts
    assert "One source gives the preferential origin (EU-Japan EPA): EU." in texts
    assert not any("disagree" in text for text in texts)
    # A draft that writes "EU" must cite evidence that says EU.
    assert countries_in("Origin is EU per the declaration") == {"EU"}
    assert countries_in("Made in the European Union") == {"EU"}
