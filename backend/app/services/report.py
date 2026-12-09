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

The report text lives in app/i18n/messages.py ("rep." keys), in English and Spanish.
"""

import html
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import APP_DISPLAY_NAME
from app.db.models import CaseEvent, InvestigationCase
from app.i18n import DEFAULT_LOCALE, MESSAGES, localize_label, localized, rule_text, t
from app.rules.definitions import RULES
from app.schemas.cases import CaseDetail, ClaimOut, DimensionOut, FlagOut
from app.services import cases, flags, narrative

REPORT_VERSION = "report-1"

# Report wording lives in app/i18n/messages.py under "rep." keys, in English and Spanish
# (D-041). Each function takes `loc`, the language the page is written in.


def word(loc: str, group: str, value: str | None) -> str:
    """A fixed value (status, type, relation...) in words: "rep.<group>.<value>".

    Values we have no words for are shown as they are."""
    if value is None:
        return ""
    key = f"rep.{group}.{value}"
    return t(loc, key) if key in MESSAGES["en"] else value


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


def summary_for_report(
    session: Session, case: InvestigationCase, loc: str = DEFAULT_LOCALE
) -> ReportSummary:
    """Newest narrative if it is up to date; else a fresh template narrative (not stored)."""
    analyzed_at = cases.last_analyzed(session, case)
    row = narrative.latest(session, case)
    if row is not None and (analyzed_at is None or row.created_at >= analyzed_at):
        if row.method == "llm":
            source = t(loc, "rep.src.llm", provider=row.provider, model=row.model)
        else:
            source = t(loc, "rep.src.template")
        source = t(
            loc,
            "rep.src.when",
            source=source,
            when=f"{row.created_at:%Y-%m-%d %H:%M}",
            who=row.created_by,
        )
        draft, evidence = narrative.localized_content(row, loc)
        return ReportSummary(
            source=source,
            statements=[s.model_dump() for s in draft.statements],
            insufficient_evidence=draft.insufficient_evidence,
            caveat=draft.caveat,
            evidence=evidence,
        )

    facts = flags.load_facts(session, case)
    open_flags = [f for f in flags.case_flags(session, case) if f.status == "open"]
    pack = narrative.build_pack(facts, open_flags, analyzed_at is not None)
    messages = narrative.template_messages(pack)
    problems = narrative.check_draft(narrative.draft_from_messages(messages, "en"), pack)
    assert not problems, problems  # same guarantee as narrative.generate()
    draft = narrative.draft_from_messages(messages, loc)
    return ReportSummary(
        source=t(loc, "rep.src.fresh"),
        statements=[s.model_dump() for s in draft.statements],
        insufficient_evidence=draft.insufficient_evidence,
        caveat=draft.caveat,
        evidence=[
            {
                "id": i.id,
                "text": localized(i.text, i.text_msg, loc),
                "label": localize_label(i.label, loc),
                "page": i.page,
            }
            for i in pack
        ],
        note=t(loc, "rep.src.stale") if row is not None else None,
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


def gaps_for(detail: CaseDetail, summary: ReportSummary, loc: str = DEFAULT_LOCALE) -> list[str]:
    """Everything still missing or undecided, in plain sentences."""
    out: list[str] = []
    if detail.analyzed_at is None:
        out.append(t(loc, "rep.not_analyzed"))
    out.extend(summary.insufficient_evidence)
    completeness = next((d for d in detail.dimensions if d.key == "evidence_completeness"), None)
    if completeness:
        missing = completeness.inputs.get("missing", [])
        if missing:
            names = ", ".join(word(loc, "evtype", m) for m in missing)
            out.append(t(loc, "rep.gap.missing_types", names=names))
    for m in detail.needs_review:
        label = word(loc, "field", m.field_name)
        out.append(t(loc, "rep.gap.unreadable", label=label, raw=m.raw_value, doc=m.document_name))
    pending = [m for m in detail.matches if m.status == "pending"]
    if pending:
        out.append(t(loc, "rep.gap.pending_matches", n=len(pending)))
    for m in detail.unmatched:
        out.append(t(loc, "rep.gap.unmatched", raw=m.raw_value, doc=m.document_name))
    asked = [f for f in detail.flags if f.status == "open" and f.review_status == "needs_info"]
    for f in asked:
        out.append(t(loc, "rep.gap.needs_info", rule=f.rule_id, title=f.title))
    unreviewed = [f for f in detail.flags if f.status == "open" and f.review_status == "unreviewed"]
    if unreviewed:
        out.append(t(loc, "rep.gap.unreviewed", n=len(unreviewed)))
    current = detail.conclusions[0] if detail.conclusions else None
    if detail.analyzed_at is not None and current is None:
        out.append(t(loc, "rep.gap.no_conclusion"))
    elif current is not None:
        if current.expired:
            out.append(t(loc, "rep.gap.conclusion_expired", date=str(current.valid_until)))
        if any(not e.still_in_case for e in current.evidence):
            out.append(t(loc, "rep.gap.conclusion_evidence_gone"))
    return out


# ---------------------------------------------------------------- HTML pieces


def _list(items: Iterable[str], empty: str) -> str:
    items = list(items)
    if not items:
        return f'<p class="muted">{esc(empty)}</p>'
    return "<ul>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def _head(loc: str, *keys: str) -> str:
    """A table header row from message keys."""
    return "<thead><tr>" + "".join(f"<th>{esc(t(loc, k))}</th>" for k in keys) + "</tr></thead>"


def _dimension_line(d: DimensionOut, loc: str) -> str:
    i = d.inputs
    none = t(loc, "rep.none")
    if d.key == "evidence_completeness":
        have = ", ".join(word(loc, "evtype", x) for x in i.get("present", [])) or none
        miss = ", ".join(word(loc, "evtype", x) for x in i.get("missing", [])) or none
        return t(loc, "rep.dimline.completeness", have=have, miss=miss)
    if d.key == "data_consistency":
        n = i.get("open_flags", 0)
        if n == 0:
            return t(loc, "rep.dimline.no_conflicts")
        return t(loc, "rep.dimline.conflicts", n=n, rules=", ".join(i.get("rules", [])))
    if d.key == "supplier_identity":
        return t(
            loc,
            "rep.dimline.identity",
            level=word(loc, "level", i.get("level")),
            confirmed=i.get("confirmed", 0),
            pending=i.get("pending", 0),
        )
    if d.key == "document_freshness":
        docs = i.get("documents", [])
        parts = [f"{x['file_name']}: {word(loc, 'fresh', x['state'])}" for x in docs] or [
            t(loc, "rep.dimline.no_origin_docs")
        ]
        return t(loc, "rep.dimline.freshness", date=i.get("check_date"), parts="; ".join(parts))
    if d.key == "origin_conflict":
        declared = (
            "; ".join(f"{x['value']} ({', '.join(x['sources'])})" for x in i.get("declared", []))
            or none
        )
        recorded = i.get("recorded") or none
        return t(loc, "rep.dimline.origin", declared=declared, recorded=recorded)
    return ""


def _dimensions(detail: CaseDetail, loc: str) -> str:
    rows = "".join(
        f"<tr><td>{esc(word(loc, 'dim', d.key))}</td>"
        f'<td><span class="pill {esc(d.status)}">{esc(word(loc, "dimstatus", d.status))}'
        f"</span></td><td>{esc(_dimension_line(d, loc))}</td></tr>"
        for d in detail.dimensions
    )
    head = _head(loc, "rep.th.view", "rep.th.status", "rep.th.based_on")
    return f"<table>{head}<tbody>{rows}</tbody></table>"


def _summary(summary: ReportSummary, loc: str) -> str:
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
    head = _head(loc, "rep.th.id", "rep.th.says", "rep.th.source")
    parts.append(f"<h3>{esc(t(loc, 'rep.h.cited'))}</h3><table>{head}<tbody>{rows}</tbody></table>")
    return "".join(parts)


def _evidence_item(label: str, page: int | None, excerpt: str | None, note: str | None) -> str:
    where = esc(label)
    text = f" — <q>{esc(excerpt)}</q>" if excerpt else ""
    extra = f' <span class="muted">({esc(note)})</span>' if note else ""
    return f"<li>{where}{text}{extra}</li>"


def _flag(f: FlagOut, loc: str) -> str:
    evidence = "".join(_evidence_item(e.label, e.page, e.excerpt, e.note) for e in f.evidence)
    decisions = "".join(
        "<li>"
        + esc(
            t(
                loc,
                "rep.flag.decision_by",
                decision=word(loc, "decision", d.decision),
                who=d.decided_by,
                when=f"{d.decided_at:%Y-%m-%d %H:%M}",
            )
        )
        + (f": “{esc(d.note)}”" if d.note else "")
        + (
            " · " + esc(t(loc, "rep.decision.values_then", inputs=_inputs_text(d.inputs_then)))
            if d.inputs_then
            else ""
        )
        + "</li>"
        for d in f.decisions
    )
    inputs = _inputs_text(f.inputs)
    unconfirmed = _unconfirmed_text(f, loc)
    review = t(
        loc, "rep.flag.review", rule_name=f.rule_name, review=word(loc, "review", f.review_status)
    )
    return (
        f'<div class="flag sev-{esc(f.severity)}">'
        f"<h3>{esc(f.rule_id)} v{esc(f.rule_version)} · {esc(t(loc, f'sev.{f.severity}'))} · "
        f"{esc(f.title)}</h3>"
        f'<p class="muted">{esc(review)}</p>'
        + (f'<p class="warn-box">{esc(unconfirmed)}</p>' if unconfirmed else "")
        + f"<p>{esc(f.explanation)}</p>"
        f"<p><strong>{esc(t(loc, 'rep.flag.action'))}</strong> {esc(f.suggested_action)}</p>"
        + (
            f'<p class="muted small">{esc(t(loc, "rep.flag.inputs", inputs=inputs))}</p>'
            if inputs
            else ""
        )
        + f"<p><strong>{esc(t(loc, 'rep.flag.evidence'))}</strong></p><ul>{evidence}</ul>"
        + (
            f"<p><strong>{esc(t(loc, 'rep.flag.decisions'))}</strong></p><ul>{decisions}</ul>"
            if decisions
            else ""
        )
        + "</div>"
    )


def _unconfirmed_text(f: FlagOut, loc: str) -> str:
    """D-050: the flag rests on readings nobody has confirmed; say which, or ""."""
    if not f.unconfirmed_readings:
        return ""
    items = "; ".join(
        t(
            loc,
            "rep.flag.unconfirmed_item",
            raw=r.raw_value,
            field=r.field_label,
            read_as=r.read_as or t(loc, "ev.not_understood"),
            confidence=r.confidence,
            label=r.label,
        )
        for r in f.unconfirmed_readings
    )
    return t(loc, "rep.flag.unconfirmed", items=items)


def _inputs_text(inputs: dict) -> str:
    return "; ".join(f"{k}: {v}" for k, v in inputs.items())


def _resolved_line(f, loc: str) -> str:
    """A resolved flag and why it went away (D-046): a fix is not a switched-off rule."""
    why = word(loc, "resolved", f.resolved_reason or "unknown")
    return f"{f.rule_id} v{f.rule_version}: {f.title} — {why}"


def _flags(detail: CaseDetail, loc: str) -> str:
    open_flags = [f for f in detail.flags if f.status == "open"]
    resolved = [f for f in detail.flags if f.status == "resolved"]
    if not detail.analyzed_at:
        body = f'<p class="muted">{esc(t(loc, "rep.not_analyzed"))}</p>'
    elif not open_flags:
        body = f"<p>{esc(t(loc, 'rep.flags.none'))}</p>"
    else:
        body = "".join(_flag(f, loc) for f in open_flags)
    if resolved:
        body += f"<h3>{esc(t(loc, 'rep.flags.resolved'))}</h3>" + _list(
            (_resolved_line(f, loc) for f in resolved), ""
        )
    return body


def _conclusion(detail: CaseDetail, loc: str) -> str:
    """The analyst's conclusion (D-047), clearly a person's decision, with what it rests on."""
    if not detail.conclusions:
        return f'<p class="muted">{esc(t(loc, "rep.concl.none"))}</p>'
    c, earlier = detail.conclusions[0], detail.conclusions[1:]
    until = str(c.valid_until) if c.valid_until else t(loc, "rep.concl.no_end")
    if c.expired:
        until += f" ({t(loc, 'rep.concl.expired')})"
    rows = [
        ("rep.concl.country", c.country),
        ("rep.concl.kind", word(loc, "kind", c.origin_kind)),
        ("rep.concl.framework", c.framework),
        ("rep.concl.jurisdiction", c.jurisdiction),
        ("rep.concl.valid_until", until),
        ("rep.concl.note", c.note),
    ]
    facts = "".join(f"<dt>{esc(t(loc, k))}</dt><dd>{esc(v)}</dd>" for k, v in rows if v)
    evidence = "".join(
        "<li>"
        + esc(f"{word(loc, 'claim', e.claim_type)}: {e.value} · {e.label}")
        + (f' <span class="muted">“{esc(e.excerpt)}”</span>' if e.excerpt else "")
        + (
            ""
            if e.still_in_case
            else f' <span class="bad">({esc(t(loc, "rep.concl.gone"))})</span>'
        )
        + "</li>"
        for e in c.evidence
    )
    by = t(
        loc,
        "rep.concl.by_person",
        who=c.decided_by,
        when=f"{c.decided_at:%Y-%m-%d %H:%M}",
        app=APP_DISPLAY_NAME,
    )
    body = (
        f'<p class="caveat-inline" data-testid="conclusion-by">{esc(by)}</p>'
        f"<dl>{facts}</dl>"
        f"<p><strong>{esc(t(loc, 'rep.concl.evidence'))}</strong></p><ul>{evidence}</ul>"
    )
    if c.open_high_flags:
        flags_text = ", ".join(f"{f.rule_id} ({f.title})" for f in c.open_high_flags)
        body += f'<p class="bad">{esc(t(loc, "rep.concl.open_high", flags=flags_text))}</p>'
    if earlier:
        body += f"<h3>{esc(t(loc, 'rep.concl.earlier'))}</h3>" + _list(
            (
                t(
                    loc,
                    "rep.concl.earlier_line",
                    country=e.country,
                    kind=word(loc, "kind", e.origin_kind),
                    who=e.decided_by,
                    when=f"{e.decided_at:%Y-%m-%d %H:%M}",
                )
                for e in earlier
            ),
            "",
        )
    return body


def _claim(c: ClaimOut, loc: str) -> str:
    printed = (
        f' <span class="muted">{esc(t(loc, "rep.claim.printed", value=c.value_as_printed))}</span>'
        if c.value_as_printed and c.value_as_printed != c.value
        else ""
    )
    source = c.source
    mine = (
        "" if source.document_id else f' <span class="muted">{esc(t(loc, "rep.claim.mine"))}</span>'
    )
    where = esc(source.label) + mine
    excerpt = f" — <q>{esc(source.excerpt)}</q>" if source.excerpt else ""
    relations = "".join(
        f'<li class="{"bad" if ev.relation == "contradicts" else "muted"}">'
        f"{esc(word(loc, 'rel', ev.relation))}: {esc(ev.source.label)}</li>"
        for ev in c.evidence[1:]
    )
    return (
        f"<tr><td><strong>{esc(c.value)}</strong>{printed}{_kind(c, loc)}</td>"
        f"<td>{esc(c.asserted_by)}" + (f", {c.asserted_on}" if c.asserted_on else "") + "</td>"
        f"<td>{where}{excerpt}" + (f"<ul>{relations}</ul>" if relations else "") + "</td></tr>"
    )


def _kind(c: ClaimOut, loc: str) -> str:
    """Which kind of origin a declared origin is about (D-048); empty for other claims."""
    if c.claim_type != "declared_origin" or not c.origin_kind:
        return ""
    text = word(loc, "kind", c.origin_kind)
    if c.origin_kind == "preferential" and c.preference_agreement:
        text += f" · {c.preference_agreement}"
    css = "pill" if c.origin_kind != "not_stated" else "muted"
    return f' <span class="{css}">{esc(text)}</span>'


CLAIM_ORDER = (
    "hq_country",
    "operating_country",
    "ship_from_country",
    "manufacturing_country",
    "declared_origin",
    "manufacturer",
)


def _claims(detail: CaseDetail, loc: str) -> str:
    if not detail.claims:
        empty = t(loc, "rep.not_analyzed" if not detail.analyzed_at else "rep.claims.none")
        return f'<p class="muted">{esc(empty)}</p>'
    parts = []
    head = _head(loc, "rep.th.value", "rep.th.stated_by", "rep.th.source_evidence")
    for claim_type in CLAIM_ORDER:
        group = [c for c in detail.claims if c.claim_type == claim_type]
        # Only statements of the same kind are linked as contradicting (D-048).
        conflict = any(ev.relation == "contradicts" for c in group for ev in c.evidence)
        pill = f' <span class="pill bad">{esc(t(loc, "rep.claims.disagree"))}</span>'
        title = esc(word(loc, "claim", claim_type)) + (pill if conflict else "")
        if not group:
            no_source = esc(t(loc, "rep.claims.no_source"))
            parts.append(f'<h3>{title}</h3><p class="muted">{no_source}</p>')
            continue
        rows = "".join(_claim(c, loc) for c in group)
        kinds = ""
        if any(c.origin_kind == "preferential" for c in group):
            kinds = f'<p class="muted">{esc(t(loc, "rep.claims.kinds_note"))}</p>'
        parts.append(f"<h3>{title}</h3>{kinds}<table>{head}<tbody>{rows}</tbody></table>")
    if detail.set_aside:  # lines about other part numbers (D-052)
        lines = [
            t(
                loc,
                "rep.claims.set_aside_line",
                label=word(loc, "field", s.field_name),
                raw=s.raw_value,
                part=s.part_number,
                doc=s.document_name,
            )
            for s in detail.set_aside
        ]
        parts.append(
            f"<h3>{esc(t(loc, 'rep.claims.set_aside_title'))}</h3>"
            f'<p class="muted">{esc(t(loc, "rep.claims.set_aside_note"))}</p>' + _list(lines, "")
        )
    return "".join(parts)


def _sources(detail: CaseDetail, loc: str) -> str:
    docs = "".join(
        f"<tr><td>{esc(d.file_name)}</td><td>{esc(word(loc, 'doctype', d.doc_type))}</td>"
        f"<td>{d.page_count}</td>"
        f"<td>{esc(t(loc, 'rep.src.fields', n=d.field_count, pending=d.pending_count))}</td>"
        f'<td class="mono">{esc(d.sha256[:16])}…</td></tr>'
        for d in detail.documents
    )
    master = sorted(
        {c.source.label.split(" · ")[0] for c in detail.claims if not c.source.document_id}
    )
    head = _head(loc, "rep.th.file", "rep.th.type", "rep.th.pages", "rep.th.fields", "rep.th.sha")
    return (
        f"<h3>{esc(t(loc, 'rep.src.documents'))}</h3><table>{head}<tbody>{docs}</tbody></table>"
        f"<h3>{esc(t(loc, 'rep.src.master'))}</h3>" + _list(master, t(loc, "rep.src.no_master"))
    )


def _rules(loc: str) -> str:
    rows = []
    for r in RULES:
        name, description, _ = rule_text(r, loc)
        rows.append(
            f"<tr><td>{esc(r.rule_id)}</td><td>{esc(r.version)}</td><td>{esc(name)}</td>"
            f"<td>{esc(description)}</td></tr>"
        )
    head = _head(loc, "rep.th.rule", "rep.th.version", "rep.th.name", "rep.th.fires")
    return f"<table>{head}<tbody>{''.join(rows)}</tbody></table>"


def _timeline(events: list[CaseEvent], loc: str) -> str:
    rows = []
    for e in events:
        payload = e.payload or {}
        who = payload.get("actor", "")
        detail = ", ".join(
            f"{k}: {v}" for k, v in payload.items() if k not in {"actor"} and not k.endswith("_id")
        )
        rows.append(
            f"<tr><td>{e.created_at:%Y-%m-%d %H:%M}</td>"
            f"<td>{esc(word(loc, 'event', e.type))}</td><td>{esc(who)}</td>"
            f"<td>{esc(detail)}</td></tr>"
        )
    head = _head(loc, "rep.th.when", "rep.th.what", "rep.th.who", "rep.th.details")
    return f"<table>{head}<tbody>{''.join(rows)}</tbody></table>"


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
.warn-box{background:#fef0c7;border-left:4px solid #b54708;padding:6px 10px}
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
    loc: str = DEFAULT_LOCALE,
) -> str:
    not_set = t(loc, "rep.no_subject")
    supplier = (
        f"{detail.supplier.supplier_code} · {detail.supplier.legal_name}"
        if detail.supplier
        else not_set
    )
    product = f"{detail.product.sku} · {detail.product.name}" if detail.product else not_set
    analyzed = (
        f"{detail.analyzed_at:%Y-%m-%d %H:%M} UTC" if detail.analyzed_at else t(loc, "rep.never")
    )
    open_count = sum(f.status == "open" for f in detail.flags)
    generated = f"{generated_at:%Y-%m-%d %H:%M} UTC · {REPORT_VERSION}"
    rows = [
        ("rep.fact.supplier", esc(supplier)),
        ("rep.fact.product", esc(product)),
        ("rep.fact.status", esc(word(loc, "status", detail.status))),
        ("rep.fact.check_date", esc(detail.check_date or not_set)),
        ("rep.fact.analyzed", esc(analyzed)),
        ("rep.fact.documents", len(detail.documents)),
        ("rep.fact.claims", len(detail.claims)),
        ("rep.fact.open_flags", open_count),
        ("rep.fact.generated", generated),
    ]
    facts = "<dl>" + "".join(f"<dt>{esc(t(loc, k))}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>"
    sections = [
        ("rep.sec.summary", _summary(summary, loc)),
        ("rep.sec.conclusion", _conclusion(detail, loc)),
        ("rep.sec.facts", facts),
        ("rep.sec.dashboard", _dimensions(detail, loc)),
        ("rep.sec.flags", _flags(detail, loc)),
        ("rep.sec.claims", _claims(detail, loc)),
        ("rep.sec.gaps", _list(gaps_for(detail, summary, loc), t(loc, "rep.gaps.none"))),
        ("rep.sec.sources", _sources(detail, loc)),
        ("rep.sec.rules", _rules(loc)),
        ("rep.sec.history", _timeline(events, loc)),
    ]
    body = "".join(
        f'<section id="s{n}"><h2>{esc(t(loc, key))}</h2>{content}</section>'
        for n, (key, content) in enumerate(sections, start=1)
    )
    caveat = esc(t(loc, "rep.caveat"))
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{esc(loc)}"><head><meta charset="utf-8">'
        # The same no-script policy as the HTTP header, inside the page itself, so it
        # still applies when the page is opened from a saved file or a blob: URL (D-032).
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex">'
        f"<title>{esc(t(loc, 'rep.title', app=APP_DISPLAY_NAME, case=detail.title))}</title>"
        f"<style>{STYLE}</style></head><body>"
        f'<div class="demo" role="note">{esc(t(loc, "rep.demo"))}</div>'
        f'<p class="muted">{esc(t(loc, "rep.header", app=APP_DISPLAY_NAME))}</p>'
        f"<h1>{esc(detail.title)}</h1>"
        f'<p class="caveat" data-testid="caveat">{caveat}</p>'
        f'<p class="print-hint muted small">{esc(t(loc, "rep.print_hint"))}</p>'
        f"{body}"
        f'<p class="caveat">{caveat}</p>'
        "</body></html>"
    )
