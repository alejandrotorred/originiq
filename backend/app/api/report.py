"""Route for the case report (Stage 7). Thin: the work is in services/report.py."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.api.cases import detail_out, get_case_or_404
from app.api.deps import LocaleDep, SessionDep, WorkspaceDep
from app.services import report

router = APIRouter(tags=["report"])

# The report shows untrusted document text. Everything is escaped; this header is the
# second guard: the page may not run scripts, load anything, or submit forms (D-029).
REPORT_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
        "form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}


@router.get(
    "/workspaces/{workspace_id}/cases/{case_id}/report",
    response_class=HTMLResponse,
    responses={200: {"content": {"text/html": {}}}},
)
def case_report(
    workspace: WorkspaceDep,
    case_id: uuid.UUID,
    session: SessionDep,
    locale: LocaleDep,
    download: bool = False,
):
    """The case report as one HTML page, in the Accept-Language language (D-041).
    `?download=true` saves it as a file instead."""
    case = get_case_or_404(session, workspace, case_id)
    page = report.render_case_report(
        detail_out(session, case, locale),
        report.summary_for_report(session, case, locale),
        report.case_timeline(session, case),
        datetime.now(UTC),
        locale,
        report.printed_identifiers(session, case),
    )
    headers = dict(REPORT_HEADERS)
    if download:
        # The case id is a UUID, so the file name is always safe.
        headers["Content-Disposition"] = f'attachment; filename="case-report-{case.id}.html"'
    return HTMLResponse(page, headers=headers)
