"""Case report: one self-contained HTML page a reviewer can read, save or print to PDF.

What goes in (docs/03-prd.md AC8): summary, case facts, claims, evidence, gaps, flags,
sources and the reviewer caveat; plus the rules that ran and the case history, so a
reader can see how the findings were produced.

How it is built:
- The route gives us the same CaseDetail the case screen shows, so the report and the
  screen can never disagree.
- The summary is the newest stored narrative if it was written after the latest
  analysis; otherwise a fresh template narrative is made for the report (not stored).
- HTML is built with the standard library. Every value goes through `esc()` because
  document text is untrusted (a PDF could contain "<script>"). The route also sends a
  Content-Security-Policy that forbids scripts, as a second guard (D-029).

The report text lives in TEXT below (the backend's one place for report wording).
"""

import html
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import APP_DISPLAY_NAME
from app.db.models import CaseEvent, InvestigationCase
from app.rules.definitions import RULES
from app.schemas.cases import CaseDetail, ClaimOut, DimensionOut, FlagOut
from app.services import cases, flags, narrative

REPORT_VERSION = "report-1"

TEXT = {
    "demo": "Demo data — all companies, products and documents are fictional.",
    "caveat": (
        "Reviewer caveat: this report organises what the sources say and what the rules "
        "found. It is not a legal country-of-origin determination, a tariff classification "
        "or legal advice. Only a reviewer's decision can establish origin."
    ),
    "print_hint": "To make a PDF, use your browser's Print → Save as PDF.",
    "not_analyzed": "The case has not been analysed yet: no claims or flags exist.",
    "no_subject": "not set",
}
CLAIM_LABELS = {
    "hq_country": "Head office",
    "operating_country": "Operating site",
    "ship_from_country": "Ship-from",
    "manufacturing_country": "Manufacturing site",
    "declared_origin": "Declared origin",
    "manufacturer": "Manufacturer",
}
DIMENSION_LABELS = {
    "evidence_completeness": "Evidence completeness",
    "data_consistency": "Data consistency",
    "supplier_identity": "Supplier identity",
    "document_freshness": "Document freshness",
    "origin_conflict": "Origin statements",
}
DIMENSION_STATUS = {"good": "OK", "warn": "Check", "bad": "Problem", "unknown": "No data"}
REVIEW_WORDS = {
    "unreviewed": "Not reviewed",
    "accepted": "Accepted",
    "dismissed": "Dismissed",
    "needs_info": "Needs info",
}
DECISION_WORDS = {"accept": "Accepted", "dismiss": "Dismissed", "needs_info": "Needs info"}
EVIDENCE_TYPES = {
    "origin_document": "declaration or certificate",
    "invoice": "invoice",
    "tech_sheet": "technical sheet",
    "bom": "bill of materials",
    "manufacturer": "manufacturer named",
}
FIELD_LABELS = {
    "declared_origin": "Declared origin",
    "manufacturing_country": "Manufacturing site",
    "ship_from_country": "Ship-from",
    "supplier_name": "Supplier name",
    "manufacturer_name": "Manufacturer",
    "part_number": "Part number",
    "document_date": "Document date",
    "valid_to": "Valid until",
}


def esc(value: object) -> str:
    """Escape any value for HTML text or a quoted attribute. None becomes an empty string."""
    return "" if value is None else html.escape(str(value), quote=True)


# ---------------------------------------------------------------- summary for the report


@dataclass
class ReportSummary:
    source: str  # plain words: where this summary came from
    statements: list[dict]  # {"text", "citations"}
    insufficient_evidence: list[str]
    caveat: str
    evidence: list[dict]  # {"id", "text", "label", "page"}
    note: str | None = None


def summary_for_report(session: Session, case: InvestigationCase) -> ReportSummary:
    """Newest narrative if it is up to date; else a fresh template narrative (not stored)."""
    analyzed_at = cases.last_analyzed(session, case)
    row = narrative.latest(session, case)
    if row is not None and (analyzed_at is None or row.created_at >= analyzed_at):
        if row.method == "llm":
            source = f"Written by AI ({row.provider}, {row.model}) and checked against the evidence"
        else:
            source = "Written without AI (fixed template)"
        source += f" on {row.created_at:%Y-%m-%d %H:%M} UTC by {row.created_by}."
        content = row.content
        return ReportSummary(
            source=source,
            statements=content["statements"],
            insufficient_evidence=content.get("insufficient_evidence", []),
            caveat=content["caveat"],
            evidence=row.evidence,
        )

    facts = flags.load_facts(session, case)
    open_flags = [f for f in flags.case_flags(session, case) if f.status == "open"]
    pack = narrative.build_pack(facts, open_flags, analyzed_at is not None)
    draft = narrative.template_draft(pack)
    problems = narrative.check_draft(draft, pack)
    assert not problems, problems  # same guarantee as narrative.generate()
    return ReportSummary(
        source="Written without AI (fixed template) for this report.",
        statements=[s.model_dump() for s in draft.statements],
        insufficient_evidence=draft.insufficient_evidence,
        caveat=draft.caveat,
        evidence=[{"id": i.id, "text": i.text, "label": i.label, "page": i.page} for i in pack],
        note=(
            "The stored case summary is older than the latest analysis, so it was not used."
            if row is not None
            else None
        ),
    )


def case_timeline(session: Session, case: InvestigationCase) -> list[CaseEvent]:
    return list(
        session.scalars(
            select(CaseEvent)
            .where(CaseEvent.case_id == case.id)
            .order_by(CaseEvent.created_at, CaseEvent.id)
        )
    )


# ---------------------------------------------------------------- gaps


def gaps_for(detail: CaseDetail, summary: ReportSummary) -> list[str]:
    """Everything still missing or undecided, in plain sentences."""
    out: list[str] = []
    if detail.analyzed_at is None:
        out.append(TEXT["not_analyzed"])
    out.extend(summary.insufficient_evidence)
    completeness = next((d for d in detail.dimensions if d.key == "evidence_completeness"), None)
    if completeness:
        missing = completeness.inputs.get("missing", [])
        if missing:
            names = ", ".join(EVIDENCE_TYPES.get(m, m) for m in missing)
            out.append(f"Evidence types not in the case: {names}.")
    for m in detail.needs_review:
        label = FIELD_LABELS.get(m.field_name, m.field_name)
        out.append(
            f'{label} "{m.raw_value}" in {m.document_name} could not be read; '
            "a reviewer must correct it before it counts as evidence."
        )
    pending = [m for m in detail.matches if m.status == "pending"]
    if pending:
        out.append(f"{len(pending)} supplier/product match(es) wait for a reviewer's decision.")
    for m in detail.unmatched:
        out.append(f'"{m.raw_value}" in {m.document_name} matches no record in your data.')
    asked = [f for f in detail.flags if f.status == "open" and f.review_status == "needs_info"]
    for f in asked:
        out.append(f"A reviewer asked for more information on flag {f.rule_id}: {f.title}.")
    unreviewed = [f for f in detail.flags if f.status == "open" and f.review_status == "unreviewed"]
    if unreviewed:
        out.append(f"{len(unreviewed)} open flag(s) have not been reviewed yet.")
    return out


# ---------------------------------------------------------------- HTML pieces


def _list(items: Iterable[str], empty: str) -> str:
    items = list(items)
    if not items:
        return f'<p class="muted">{esc(empty)}</p>'
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def _dimension_line(d: DimensionOut) -> str:
    i = d.inputs
    if d.key == "evidence_completeness":
        have = ", ".join(EVIDENCE_TYPES.get(x, x) for x in i.get("present", [])) or "none"
        miss = ", ".join(EVIDENCE_TYPES.get(x, x) for x in i.get("missing", [])) or "none"
        return f"Have: {have}. Missing: {miss}."
    if d.key == "data_consistency":
        n = i.get("open_flags", 0)
        return (
            "No open conflict flags."
            if n == 0
            else (f"{n} open conflict flag(s): {', '.join(i.get('rules', []))}.")
        )
    if d.key == "supplier_identity":
        return (
            f"Level: {i.get('level')}; confirmed {i.get('confirmed', 0)}, "
            f"pending {i.get('pending', 0)}."
        )
    if d.key == "document_freshness":
        docs = i.get("documents", [])
        parts = [f"{x['file_name']}: {x['state']}" for x in docs] or ["no origin documents"]
        return f"Checked on {i.get('check_date')}. " + "; ".join(parts) + "."
    if d.key == "origin_conflict":
        declared = (
            "; ".join(f"{x['value']} ({', '.join(x['sources'])})" for x in i.get("declared", []))
            or "none"
        )
        recorded = i.get("recorded") or "none"
        return f"Declared in documents: {declared}. Recorded in your data: {recorded}."
    return ""


def _dimensions(detail: CaseDetail) -> str:
    rows = "".join(
        f"<tr><td>{esc(DIMENSION_LABELS.get(d.key, d.key))}</td>"
        f'<td><span class="pill {esc(d.status)}">{esc(DIMENSION_STATUS.get(d.status, d.status))}'
        f"</span></td><td>{esc(_dimension_line(d))}</td></tr>"
        for d in detail.dimensions
    )
    return (
        "<table><thead><tr><th>View</th><th>Status</th><th>Based on</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _summary(summary: ReportSummary) -> str:
    parts = [f'<p class="muted">{esc(summary.source)}</p>']
    if summary.note:
        parts.append(f'<p class="muted">{esc(summary.note)}</p>')
    parts.append("<ol>")
    for s in summary.statements:
        cites = ", ".join(s["citations"])
        parts.append(f'<li>{esc(s["text"])} <span class="cite">[{esc(cites)}]</span></li>')
    parts.append("</ol>")
    parts.append(f'<p class="caveat-inline">{esc(summary.caveat)}</p>')
    rows = "".join(
        f"<tr><td>{esc(e['id'])}</td><td>{esc(e.get('text'))}</td>"
        f"<td>{esc(e.get('label') or '')}</td></tr>"
        for e in summary.evidence
    )
    parts.append(
        "<h3>Cited evidence</h3><table><thead><tr><th>Id</th><th>What it says</th>"
        f"<th>Source</th></tr></thead><tbody>{rows}</tbody></table>"
    )
    return "".join(parts)


def _evidence_item(label: str, page: int | None, excerpt: str | None, note: str | None) -> str:
    where = esc(label)
    text = f" — <q>{esc(excerpt)}</q>" if excerpt else ""
    extra = f' <span class="muted">({esc(note)})</span>' if note else ""
    return f"<li>{where}{text}{extra}</li>"


def _flag(f: FlagOut) -> str:
    evidence = "".join(_evidence_item(e.label, e.page, e.excerpt, e.note) for e in f.evidence)
    decisions = "".join(
        f"<li>{esc(DECISION_WORDS.get(d.decision, d.decision))} by {esc(d.decided_by)}, "
        f"{d.decided_at:%Y-%m-%d %H:%M} UTC" + (f": “{esc(d.note)}”" if d.note else "") + "</li>"
        for d in f.decisions
    )
    inputs = "; ".join(f"{k}: {v}" for k, v in f.inputs.items())
    return (
        f'<div class="flag sev-{esc(f.severity)}">'
        f"<h3>{esc(f.rule_id)} v{esc(f.rule_version)} · {esc(f.severity)} · {esc(f.title)}</h3>"
        f'<p class="muted">{esc(f.rule_name)} · Review: '
        f"{esc(REVIEW_WORDS.get(f.review_status, f.review_status))}</p>"
        f"<p>{esc(f.explanation)}</p>"
        f"<p><strong>Suggested action:</strong> {esc(f.suggested_action)}</p>"
        + (f'<p class="muted small">Values the rule used: {esc(inputs)}</p>' if inputs else "")
        + f"<p><strong>Evidence</strong></p><ul>{evidence}</ul>"
        + (f"<p><strong>Decisions</strong></p><ul>{decisions}</ul>" if decisions else "")
        + "</div>"
    )


def _flags(detail: CaseDetail) -> str:
    open_flags = [f for f in detail.flags if f.status == "open"]
    resolved = [f for f in detail.flags if f.status == "resolved"]
    if not detail.analyzed_at:
        body = f'<p class="muted">{esc(TEXT["not_analyzed"])}</p>'
    elif not open_flags:
        body = "<p>No rule found a problem in the current evidence.</p>"
    else:
        body = "".join(_flag(f) for f in open_flags)
    if resolved:
        body += "<h3>Resolved (the rule no longer fires)</h3>" + _list(
            (f"{f.rule_id} v{f.rule_version}: {f.title}" for f in resolved), ""
        )
    return body


def _claim(c: ClaimOut) -> str:
    printed = (
        f' <span class="muted">(printed “{esc(c.value_as_printed)}”)</span>'
        if c.value_as_printed and c.value_as_printed != c.value
        else ""
    )
    source = c.source
    mine = "" if source.document_id else ' <span class="muted">(your records)</span>'
    where = esc(source.label) + mine
    excerpt = f" — <q>{esc(source.excerpt)}</q>" if source.excerpt else ""
    relations = "".join(
        f'<li class="{"bad" if ev.relation == "contradicts" else "muted"}">'
        f"{esc(ev.relation)}: {esc(ev.source.label)}</li>"
        for ev in c.evidence[1:]
    )
    return (
        f"<tr><td><strong>{esc(c.value)}</strong>{printed}</td>"
        f"<td>{esc(c.asserted_by)}" + (f", {c.asserted_on}" if c.asserted_on else "") + "</td>"
        f"<td>{where}{excerpt}" + (f"<ul>{relations}</ul>" if relations else "") + "</td></tr>"
    )


def _claims(detail: CaseDetail) -> str:
    if not detail.claims:
        empty = TEXT["not_analyzed"] if not detail.analyzed_at else "No statements found."
        return f'<p class="muted">{esc(empty)}</p>'
    parts = []
    for claim_type, label in CLAIM_LABELS.items():
        group = [c for c in detail.claims if c.claim_type == claim_type]
        conflict = len({c.value for c in group}) > 1
        title = esc(label) + (' <span class="pill bad">sources disagree</span>' if conflict else "")
        if not group:
            parts.append(f'<h3>{title}</h3><p class="muted">No source states this.</p>')
            continue
        rows = "".join(_claim(c) for c in group)
        parts.append(
            f"<h3>{title}</h3><table><thead><tr><th>Value</th><th>Stated by</th>"
            f"<th>Source and evidence</th></tr></thead><tbody>{rows}</tbody></table>"
        )
    return "".join(parts)


def _sources(detail: CaseDetail) -> str:
    docs = "".join(
        f"<tr><td>{esc(d.file_name)}</td><td>{esc(d.doc_type)}</td><td>{d.page_count}</td>"
        f"<td>{d.field_count} ({d.pending_count} pending review)</td>"
        f'<td class="mono">{esc(d.sha256[:16])}…</td></tr>'
        for d in detail.documents
    )
    master = sorted(
        {c.source.label.split(" · ")[0] for c in detail.claims if not c.source.document_id}
    )
    return (
        "<h3>Documents</h3><table><thead><tr><th>File</th><th>Type</th><th>Pages</th>"
        f"<th>Fields read</th><th>SHA-256</th></tr></thead><tbody>{docs}</tbody></table>"
        "<h3>Your master data</h3>" + _list(master, "No master-data statements used.")
    )


def _rules() -> str:
    rows = "".join(
        f"<tr><td>{esc(r.rule_id)}</td><td>{esc(r.version)}</td><td>{esc(r.name)}</td>"
        f"<td>{esc(r.description)}</td></tr>"
        for r in RULES
    )
    return (
        "<table><thead><tr><th>Rule</th><th>Version</th><th>Name</th><th>Fires when</th>"
        f"</tr></thead><tbody>{rows}</tbody></table>"
    )


EVENT_WORDS = {
    "case.created": "Case created",
    "document.attached": "Document attached",
    "document.detached": "Document detached",
    "case.analyzed": "Case analysed",
    "match.confirm": "Match confirmed",
    "match.reject": "Match rejected",
    "flag.accept": "Flag accepted",
    "flag.dismiss": "Flag dismissed",
    "flag.needs_info": "Flag: needs info",
    "narrative.generated": "Summary written",
}


def _timeline(events: list[CaseEvent]) -> str:
    rows = []
    for e in events:
        payload = e.payload or {}
        who = payload.get("actor", "")
        detail = ", ".join(
            f"{k}: {v}" for k, v in payload.items() if k not in {"actor"} and not k.endswith("_id")
        )
        rows.append(
            f"<tr><td>{e.created_at:%Y-%m-%d %H:%M}</td>"
            f"<td>{esc(EVENT_WORDS.get(e.type, e.type))}</td><td>{esc(who)}</td>"
            f"<td>{esc(detail)}</td></tr>"
        )
    return (
        "<table><thead><tr><th>When (UTC)</th><th>What</th><th>Who</th><th>Details</th></tr>"
        f"</thead><tbody>{''.join(rows)}</tbody></table>"
    )


STYLE = """
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d2433;max-width:960px;
margin:0 auto;padding:24px;line-height:1.45;font-size:14px}
h1{font-size:22px;margin:8px 0}h2{font-size:17px;border-bottom:2px solid #d8dde6;padding-bottom:4px;
margin-top:28px}h3{font-size:14px;margin:16px 0 6px}
table{border-collapse:collapse;width:100%;margin:6px 0 12px}th,td{border:1px solid #d8dde6;
padding:5px 7px;text-align:left;vertical-align:top}th{background:#f2f4f8}
.demo{background:#fff4d6;border:1px solid #e5c56b;padding:6px 10px;font-weight:600}
.caveat,.caveat-inline{background:#eef3ff;border-left:4px solid #3b5bdb;padding:8px 12px}
.muted{color:#5c6577}.small{font-size:12px}.mono{font-family:Consolas,monospace;font-size:12px}
.cite{color:#3b5bdb;font-size:12px}.bad{color:#b42318}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;background:#eef0f4}
.pill.good{background:#dcfae6}.pill.warn{background:#fef0c7}.pill.bad{background:#fee4e2}
.flag{border:1px solid #d8dde6;border-left-width:5px;padding:4px 12px;margin:10px 0;
break-inside:avoid}.sev-high{border-left-color:#b42318}.sev-medium{border-left-color:#dc6803}
.sev-low{border-left-color:#3b5bdb}.sev-info{border-left-color:#98a2b3}
dl{display:grid;grid-template-columns:max-content 1fr;gap:2px 14px}dt{font-weight:600}dd{margin:0}
q{quotes:"“" "”"}
@media print{body{padding:0;font-size:11px}.print-hint{display:none}h2{break-after:avoid}}
"""


def render_case_report(
    detail: CaseDetail,
    summary: ReportSummary,
    events: list[CaseEvent],
    generated_at: datetime,
) -> str:
    supplier = (
        f"{detail.supplier.supplier_code} · {detail.supplier.legal_name}"
        if detail.supplier
        else TEXT["no_subject"]
    )
    product = (
        f"{detail.product.sku} · {detail.product.name}" if detail.product else TEXT["no_subject"]
    )
    analyzed = f"{detail.analyzed_at:%Y-%m-%d %H:%M} UTC" if detail.analyzed_at else "never"
    open_count = sum(f.status == "open" for f in detail.flags)
    facts = (
        "<dl>"
        f"<dt>Supplier</dt><dd>{esc(supplier)}</dd>"
        f"<dt>Product</dt><dd>{esc(product)}</dd>"
        f"<dt>Case status</dt><dd>{esc(detail.status)}</dd>"
        f"<dt>Check date</dt><dd>{esc(detail.check_date or 'not set')}</dd>"
        f"<dt>Last analysed</dt><dd>{esc(analyzed)}</dd>"
        f"<dt>Documents</dt><dd>{len(detail.documents)}</dd>"
        f"<dt>Statements (claims)</dt><dd>{len(detail.claims)}</dd>"
        f"<dt>Open flags</dt><dd>{open_count}</dd>"
        f"<dt>Report generated</dt><dd>{generated_at:%Y-%m-%d %H:%M} UTC · {REPORT_VERSION}</dd>"
        "</dl>"
    )
    sections = [
        ("Summary", _summary(summary)),
        ("Case facts", facts),
        ("Case dashboard", _dimensions(detail)),
        ("Flags", _flags(detail)),
        ("Origin statements and evidence", _claims(detail)),
        ("Gaps and open questions", _list(gaps_for(detail, summary), "No gaps recorded.")),
        ("Sources", _sources(detail)),
        ("Rules run", _rules()),
        ("Case history", _timeline(events)),
    ]
    body = "".join(
        f'<section id="s{n}"><h2>{esc(title)}</h2>{content}</section>'
        for n, (title, content) in enumerate(sections, start=1)
    )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        # The same no-script policy as the HTTP header, inside the page itself, so it
        # still applies when the page is opened from a saved file or a blob: URL (D-032).
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex">'
        f"<title>{esc(APP_DISPLAY_NAME)} case report · {esc(detail.title)}</title>"
        f"<style>{STYLE}</style></head><body>"
        f'<div class="demo" role="note">{esc(TEXT["demo"])}</div>'
        f'<p class="muted">{esc(APP_DISPLAY_NAME)} · Case report</p>'
        f"<h1>{esc(detail.title)}</h1>"
        f'<p class="caveat" data-testid="caveat">{esc(TEXT["caveat"])}</p>'
        f'<p class="print-hint muted small">{esc(TEXT["print_hint"])}</p>'
        f"{body}"
        f'<p class="caveat">{esc(TEXT["caveat"])}</p>'
        "</body></html>"
    )
