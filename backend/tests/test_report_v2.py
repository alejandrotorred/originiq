"""Case report v2 (D-058): snapshot, actions, what the sources say, folded decisions,
rule results and the technical appendix. Each test reads the real HTML page."""

import pytest

from app.services.demo import load_demo
from tests.conftest import requires_db
from tests.test_flags_api import analyze, base, case_id, correct_china

pytestmark = requires_db


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def page_of(client, ws, cid, lang="en") -> str:
    res = client.get(f"{base(ws)}/cases/{cid}/report", headers={"Accept-Language": lang})
    assert res.status_code == 200, res.text
    return res.text


def section(page: str, sid: str) -> str:
    """The HTML of one <section id=…>, so a check cannot pass on text from elsewhere."""
    start = page.index(f'<section id="{sid}">')
    return page[start : page.index("</section>", start)]


def decide(client, ws, flag_id, decision, note=None):
    res = client.post(
        f"{base(ws)}/flags/{flag_id}/decision", json={"decision": decision, "note": note}
    )
    assert res.status_code == 200, res.text


def test_reader_first_order_and_appendix_last(client, demo):
    analyze(client, demo, 2)
    page = page_of(client, demo, case_id(client, demo, 2))
    order = ["snapshot", "actions", "sources-say", "conclusion", "flags", "rules"]
    positions = [page.index(f'<section id="{s}">') for s in order]
    assert positions == sorted(positions)
    appendix = page.index('<div class="appendix">')
    assert appendix > positions[-1]
    for sid in ("summary", "facts", "dashboard", "statements", "sources", "audit-trail"):
        assert page.index(f'<section id="{sid}">') > appendix, sid
    # One-line disclaimer on top, the full caveat once at the bottom.
    assert page.index('data-testid="disclaimer"') < positions[0]
    assert page.count("not a legal country-of-origin determination") == 1
    # "Written without AI" now lives in the appendix only.
    assert page.index("Written without AI") > appendix
    # Never wording that implies the system decides.
    assert "erified" not in page


def test_snapshot_states_status_risk_and_cites_sources(client, demo):
    analyze(client, demo, 2)
    snap = section(page_of(client, demo, case_id(client, demo, 2)), "snapshot")
    # Demo documents still have fields to check, so that is the status.
    assert "Open: readings from the documents and name matches still to be checked" in snap
    # Risk = the highest open flag severity, naming the flag (R004 is the only high one).
    assert "High, from the highest open flag: R004" in snap
    # Led by the source, never "the origin is".
    assert "Sources disagree on the declared origin:" in snap
    assert "VN according to case2_certificate.pdf · page 1, case2_declaration.pdf · page 1" in snap
    assert "IE according to your master data (products.xlsx · row 8)" in snap
    assert "Sources also disagree on: Manufacturer." in snap
    assert "No analyst&#x27;s conclusion recorded: the origin is not established." in snap


def test_snapshot_when_sources_agree(client, demo):
    analyze(client, demo, 1)
    snap = section(page_of(client, demo, case_id(client, demo, 1)), "snapshot")
    assert "All 3 sources that state a declared origin agree: DE according to" in snap
    assert "No other question is in conflict between the sources." in snap
    assert "No open flags" in snap


def test_actions_table_names_who_to_ask_from_the_data(client, demo):
    analyze(client, demo, 2)
    actions = section(page_of(client, demo, case_id(client, demo, 2)), "actions")
    rows = actions.split("<tr")[2:]  # skip the header row
    # Most serious first: the high R004 flag leads.
    assert "R004" in rows[0] and "Supplier: Tessaline Trading Ltd" in rows[0]
    r003 = next(r for r in rows if "R003" in r)
    assert "Your master data team (internal)" in r003
    r009 = next(r for r in rows if "R009" in r)
    assert "You: check the reading in the document" in r009
    # A missing BOM is recommended, never a blocker; it is asked of the supplier.
    bom = next(r for r in rows if "No bill of materials in the case" in r)
    assert "Recommended, depends on use: needed for preferential origin" in bom
    assert "Missing" in bom
    # The gaps the table shows are not repeated below it.
    assert "have not been reviewed yet" not in actions
    assert "Evidence types not in the case" not in actions


def test_r005_shows_part_numbers_as_printed(client, demo):
    case3 = analyze(client, demo, 3)["case"]
    actions = section(page_of(client, demo, case3["id"]), "actions")
    row = next(r for r in actions.split("<tr") if "R005" in r)
    assert "No cross-reference document: case3_declaration.pdf shows part number TV-PS4810-B" in row
    # Your identifiers as printed in products.xlsx, the normalised form only as a detail.
    assert "2000000000077, PRD-3001, TV-PS4810)" in row
    assert "Compared after normalising: 2000000000077, PRD3001, TVPS4810" in row
    assert "cross-reference (equivalence) table" in row
    # Said once: not repeated as an unmatched name under "Other open points".
    assert actions.count("TV-PS4810-B") == 1


def test_needs_info_shows_waiting_and_not_asked(client, demo):
    case3 = analyze(client, demo, 3)["case"]
    r005 = next(f for f in case3["flags"] if f["rule_id"] == "R005")
    decide(client, demo, r005["id"], "needs_info", "Ask for a cross-reference table")
    actions = section(page_of(client, demo, case3["id"]), "actions")
    row = next(r for r in actions.split("<tr") if "R005" in r)
    assert "Needs info · not asked yet" in row


def test_only_the_current_decision_is_shown_earlier_ones_fold(client, demo):
    case3 = analyze(client, demo, 3)["case"]
    r005 = next(f for f in case3["flags"] if f["rule_id"] == "R005")
    decide(client, demo, r005["id"], "accept", "first look")
    decide(client, demo, r005["id"], "needs_info", "second look")
    decide(client, demo, r005["id"], "dismiss", "Same part, new catalogue number")
    page = page_of(client, demo, case3["id"])
    flags = section(page, "flags")
    current, earlier = flags.split("Current decision", 1)[1].split("<details>", 1)
    assert "Dismissed by" in current and "Same part, new catalogue number" in current
    assert "2 earlier decision(s) (all kept in the audit trail)" in earlier
    assert "first look" in earlier and "second look" in earlier
    # Nothing is dropped from the audit trail.
    trail = section(page, "audit-trail")
    for event in ("Flag accepted", "Flag: needs info", "Flag dismissed"):
        assert event in trail, event


def test_rule_results_say_not_fired_open_or_resolved(client, demo):
    case3 = analyze(client, demo, 3)["case"]
    correct_china(client, demo, case3)
    analyze(client, demo, 3)
    rules = section(page_of(client, demo, case3["id"]), "rules")

    def result(rule_id: str) -> str:
        row = next(r for r in rules.split("<tr") if f"<td>{rule_id} v" in r)
        return row.rsplit("<td>", 1)[1]

    assert result("R001").startswith("Not fired")
    assert result("R005").startswith("Open (1): Not reviewed")
    assert "Resolved (1): the data changed" in result("R008")


def test_before_analysis_says_not_known(client, demo):
    page = page_of(client, demo, case_id(client, demo, 1))
    assert "Not known: the case has not been analysed" in section(page, "snapshot")
    assert "has not been analysed yet" in section(page, "sources-say")
    assert "Not run (no analysis yet)" in section(page, "rules")


def test_sources_matrix_by_question(client, demo):
    analyze(client, demo, 2)
    matrix = section(page_of(client, demo, case_id(client, demo, 2)), "sources-say")
    assert "not a decision" in matrix
    rows = {r.split("</td>", 1)[0]: r for r in matrix.split("<tr><td>")[1:]}
    assert "conflict" in rows["Declared origin"]
    assert "conflict" in rows["Manufacturer"]
    # Manufacturer names as printed, not the normalised form.
    assert "Velmora Precision Co., Ltd." in rows["Manufacturer"]
    assert "agree" in rows["Country of dispatch (ship-from)"]
    assert "one source" in rows["Head office"]
    assert "no source" in rows["Manufacturing site"]


def test_report_v2_in_spanish(client, demo):
    analyze(client, demo, 2)
    page = page_of(client, demo, case_id(client, demo, 2), "es")
    for title in (
        "Resumen ejecutivo",
        "Acciones",
        "Lo que dicen las fuentes (no es una decisión)",
        "Reglas y sus resultados",
        "Registro de auditoría",
    ):
        assert f"<h2>{title}</h2>" in page, title
    assert "Proveedor: Tessaline Trading Ltd" in page
    assert "País de expedición (envío)" in page
    assert "Who to ask" not in page and "Snapshot" not in page
