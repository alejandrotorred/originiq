"""AC8: the case report contains summary, claims, evidence, gaps, flags, sources and the
reviewer caveat; untrusted text is escaped; the page may not run scripts."""

import pytest

from app.services.demo import load_demo
from tests.conftest import requires_db
from tests.test_flags_api import analyze, base, case_id, correct_china

pytestmark = requires_db

SECTIONS = (
    "Snapshot",
    "Actions",
    "What the sources say (not a decision)",
    "Analyst&#x27;s conclusion",  # the apostrophe is HTML-escaped
    "Flags",
    "Rules and their results",
    "Technical appendix",
    "Summary text",
    "Case facts",
    "Case dashboard",
    "Origin statements in detail",
    "Sources",
    "Audit trail",
)


@pytest.fixture
def demo(db_session, workspace, upload_dir):
    load_demo(db_session, workspace, "tester@demo.invalid", upload_dir)
    return workspace


def report(client, ws, cid, **params):
    res = client.get(f"{base(ws)}/cases/{cid}/report", params=params)
    assert res.status_code == 200, res.text
    return res


def test_report_has_every_required_part(client, demo):
    analyze(client, demo, 2)
    cid = case_id(client, demo, 2)
    res = report(client, demo, cid)
    page = res.text
    assert res.headers["content-type"].startswith("text/html")
    for title in SECTIONS:
        assert f"<h2>{title}</h2>" in page, title
    # One-line disclaimer on top, the full reviewer caveat at the bottom, the demo label.
    assert "Not a legal origin determination" in page
    assert page.count("not a legal country-of-origin determination") == 1
    assert "Demo data" in page
    # Flags with rule id + version and their evidence (document + page + excerpt).
    for rule in ("R003", "R004", "R006", "R008", "R009"):
        assert f"{rule} v" in page, rule
    assert "case2_certificate.pdf · page 1" in page
    # Claims, sources and a gap.
    assert "Declared origin" in page and "sources disagree" not in page.split("Flags")[0]
    assert "case2_invoice.pdf" in page and "suppliers.csv" in page
    assert "7 open flag(s), 7 not reviewed yet" in page
    # The summary cites its evidence ids.
    assert "[RS-1]" in page and "EV-1" in page


def test_report_before_analysis_says_so(client, demo):
    page = report(client, demo, case_id(client, demo, 1)).text
    assert "has not been analysed yet" in page
    assert "<h2>Flags</h2>" in page


def test_report_reflects_review_decisions(client, demo):
    case3 = analyze(client, demo, 3)["case"]
    correct_china(client, demo, case3)
    case3 = analyze(client, demo, 3)["case"]
    flag = next(f for f in case3["flags"] if f["rule_id"] == "R005")
    res = client.post(
        f"{base(demo)}/flags/{flag['id']}/decision",
        json={"decision": "dismiss", "note": "Same part, new catalogue number"},
    )
    assert res.status_code == 200
    page = report(client, demo, case3["id"]).text
    assert "Dismissed by" in page and "Same part, new catalogue number" in page
    assert "<h3>Resolved</h3>" in page  # R008 / R009 after the correction
    assert "the data changed (a value was corrected or updated)" in page


def test_report_uses_a_fresh_narrative_and_skips_a_stale_one(client, demo):
    analyze(client, demo, 1)
    cid = case_id(client, demo, 1)
    assert client.post(f"{base(demo)}/cases/{cid}/narrative").status_code == 200
    assert "Written without AI (fixed template) on" in report(client, demo, cid).text
    analyze(client, demo, 1)  # the stored narrative is now older than the analysis
    page = report(client, demo, cid).text
    assert "Written without AI (fixed template) for this report." in page
    assert "older than the latest analysis" in page


def test_report_escapes_untrusted_text_and_forbids_scripts(client, demo):
    res = client.post(f"{base(demo)}/cases", json={"title": '<script>alert("x")</script> & co'})
    assert res.status_code == 201
    page_res = report(client, demo, res.json()["id"])
    page = page_res.text
    assert "<script>" not in page
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; co" in page
    csp = page_res.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src" not in csp
    # The page carries the policy itself too (saved file, blob: URL in the frontend).
    assert '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';' in page


def test_report_download_sets_a_safe_file_name(client, demo):
    cid = case_id(client, demo, 1)
    res = report(client, demo, cid, download="true")
    assert res.headers["content-disposition"] == f'attachment; filename="case-report-{cid}.html"'


def test_report_of_another_workspace_is_404(client, demo, db_session):
    from app.db.models import Workspace

    other = Workspace(name="other-report-ws", is_demo=True)
    db_session.add(other)
    db_session.commit()
    res = client.get(f"/api/v1/workspaces/{other.id}/cases/{case_id(client, demo, 1)}/report")
    assert res.status_code == 404


def test_report_in_spanish_when_asked(client, demo):
    """D-041: Accept-Language: es gives the whole report in Spanish."""
    cid = case_id(client, demo, 2)
    analyze(client, demo, 2)
    res = client.get(f"{base(demo)}/cases/{cid}/report", headers={"Accept-Language": "es"})
    assert res.status_code == 200
    page = res.text
    assert '<html lang="es">' in page
    for title in ("Texto del resumen", "Datos del caso", "Alertas", "Fuentes"):
        assert f"<h2>{title}</h2>" in page, title
    assert page.count("No es una determinación legal del país de origen") == 1
    assert "Datos de demo" in page
    assert "case2_certificate.pdf · página 1" in page
    assert "Acción sugerida:" in page and "Suggested action" not in page
    assert "Escrito sin IA (plantilla fija) para este informe." in page
