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
from app.services.normalize import normalize_identifier

REPORT_VERSION = "report-2"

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


def gaps_for(
    detail: CaseDetail,
    summary: ReportSummary,
    loc: str = DEFAULT_LOCALE,
    skip_actions: bool = False,
) -> list[str]:
    """Everything still missing or undecided, in plain sentences.

    skip_actions: leave out what the Actions table already shows (missing evidence
    types, needs-info and unreviewed flags), so the report says each thing once."""
    out: list[str] = []
    if detail.analyzed_at is None:
        out.append(t(loc, "rep.not_analyzed"))
    out.extend(summary.insufficient_evidence)
    completeness = next((d for d in detail.dimensions if d.key == "evidence_completeness"), None)
    if completeness:
        missing = completeness.inputs.get("missing", [])
        if missing and not skip_actions:
            names = ", ".join(word(loc, "evtype", m) for m in missing)
            out.append(t(loc, "rep.gap.missing_types", names=names))
    for m in detail.needs_review:
        label = word(loc, "field", m.field_name)
        out.append(t(loc, "rep.gap.unreadable", label=label, raw=m.raw_value, doc=m.document_name))
    pending = [m for m in detail.matches if m.status == "pending"]
    if pending:
        out.append(t(loc, "rep.gap.pending_matches", n=len(pending)))
    # An unmatched part number that an open R005 flag already explains is said once.
    in_actions = (
        {f.inputs.get("part_number") for f in detail.flags if f.status == "open"}
        if skip_actions
        else set()
    )
    for m in detail.unmatched:
        if m.raw_value in in_actions:
            continue
        out.append(t(loc, "rep.gap.unmatched", raw=m.raw_value, doc=m.document_name))
    asked = [f for f in detail.flags if f.status == "open" and f.review_status == "needs_info"]
    for f in [] if skip_actions else asked:
        out.append(t(loc, "rep.gap.needs_info", rule=f.rule_id, title=f.title))
    unreviewed = [f for f in detail.flags if f.status == "open" and f.review_status == "unreviewed"]
    if unreviewed and not skip_actions:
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


def _decision_line(d, loc: str) -> str:
    return (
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
    )


def _decisions(f: FlagOut, loc: str) -> str:
    """The current decision, then earlier ones folded (view only, D-058: none is dropped)."""
    if not f.decisions:
        return ""
    ordered = sorted(f.decisions, key=lambda d: d.decided_at, reverse=True)
    out = (
        f"<p><strong>{esc(t(loc, 'rep.flag.current'))}</strong></p>"
        f"<ul>{_decision_line(ordered[0], loc)}</ul>"
    )
    if len(ordered) > 1:
        earlier = "".join(_decision_line(d, loc) for d in ordered[1:])
        summary = esc(t(loc, "rep.flag.earlier", n=len(ordered) - 1))
        out += f"<details><summary>{summary}</summary><ul>{earlier}</ul></details>"
    return out


def _flag(f: FlagOut, loc: str) -> str:
    evidence = "".join(_evidence_item(e.label, e.page, e.excerpt, e.note) for e in f.evidence)
    decisions = _decisions(f, loc)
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
        + decisions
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


# ---------------------------------------------------------------- v2: snapshot, actions,
# what the sources say, rule results (D-058). Every line comes from stored data and a
# fixed template; nothing here decides origin.

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2, "info": 3}

# Who can answer each rule's question (D-058). "supplier" = the case's supplier;
# "master" = your own master data (the flag compares your records with the documents);
# "you" = the analyst (a reading to check in the document itself).
RULE_ASKS = {"R003": "master", "R010": "master", "R009": "you"}

# The questions of the "What the sources say" matrix, most important first.
MATRIX_QUESTIONS = (
    "declared_origin",
    "manufacturing_country",
    "manufacturer",
    "ship_from_country",
    "hq_country",
)

# Evidence types: needed to compare sources, or only recommended (depends on use).
RECOMMENDED_TYPES = {"tech_sheet", "bom"}


def printed_identifiers(session: Session, case: InvestigationCase) -> dict[str, str]:
    """Normalised product identifier -> as printed in the imported product row.

    Rules compare normalised part numbers ("PXHA12800"), but a person recognises
    "PX-HA12-800". The imported row is kept as read (source_record.raw), so the printed
    form is any cell whose normalised text is one of the identifiers."""
    product = case.product
    if product is None:
        return {}
    wanted = {i.value for i in product.identifiers}
    out: dict[str, str] = {}
    raw = product.source_record.raw if product.source_record else {}
    for cell in (raw or {}).values():
        if isinstance(cell, str) and cell.strip():
            key = normalize_identifier(cell.strip())
            if key in wanted and key not in out:
                out[key] = cell.strip()
    return out


def _when(value: datetime | None) -> str:
    return f"{value:%Y-%m-%d}" if value else ""


def _source_name(c: ClaimOut, loc: str) -> str:
    """Where a statement comes from, led by the source: a file or your master data."""
    if c.source.document_id:
        return c.source.label
    return t(loc, "rep.src.your_records", label=c.source.label)


def _shown_value(c: ClaimOut) -> str:
    """Countries as codes; names (manufacturer) as printed, since the value is normalised."""
    if c.claim_type == "manufacturer" and c.value_as_printed:
        return c.value_as_printed
    return c.value


def _values_by_source(group: list[ClaimOut], loc: str) -> list[tuple[str, list[str]]]:
    """[(value, [source, ...])] in first-seen order; documents before your records."""
    ordered = sorted(group, key=lambda c: (c.source.document_id is None, c.source.label))
    out: dict[str, tuple[str, list[str]]] = {}
    for c in ordered:
        shown, sources = out.setdefault(c.value, (_shown_value(c), []))
        sources.append(_source_name(c, loc))
    return list(out.values())


def question_result(group: list[ClaimOut]) -> str:
    """agree / conflict / one / none for one question (conflict = a stored "contradicts")."""
    if not group:
        return "none"
    if any(ev.relation == "contradicts" for c in group for ev in c.evidence):
        return "conflict"
    return "one" if len(group) == 1 else "agree"


def _latest_decision(f: FlagOut):
    return max(f.decisions, key=lambda d: d.decided_at, default=None)


def _asked_text(f: FlagOut, loc: str) -> str:
    """For a needs-info flag: "asked on …" when the supplier was asked after the decision."""
    latest = max((d.decided_at for d in f.decisions if d.decision == "needs_info"), default=None)
    if f.info_requested_at and (latest is None or f.info_requested_at >= latest):
        return t(loc, "rep.act.asked", date=_when(f.info_requested_at))
    return t(loc, "rep.act.not_asked")


def highest_open_flag(detail: CaseDetail) -> FlagOut | None:
    open_flags = [f for f in detail.flags if f.status == "open"]
    return min(
        open_flags, key=lambda f: (SEVERITY_RANK.get(f.severity, 9), f.rule_id), default=None
    )


def case_state(detail: CaseDetail, loc: str) -> str:
    """The case status with what it means, from the same next-step rule as Today."""
    step = detail.next_step
    if step == "waiting_for_info":
        waiting = [
            f for f in detail.flags if f.status == "open" and f.review_status == "needs_info"
        ]
        asked = (
            t(loc, "rep.act.asked", date=_when(detail.waiting_asked_at))
            if detail.waiting_asked_at
            else t(loc, "rep.act.not_asked")
        )
        who = detail.supplier.legal_name if detail.supplier else t(loc, "rep.who.the_supplier")
        text = t(
            loc,
            "rep.state.waiting_for_info",
            who=who,
            rules=", ".join(sorted({f.rule_id for f in waiting})),
            asked=asked,
        )
    elif step == "review_flags":
        n = sum(f.status == "open" and f.review_status == "unreviewed" for f in detail.flags)
        text = t(loc, "rep.state.review_flags", n=n)
    elif step == "report" and detail.conclusions:
        c = detail.conclusions[0]
        text = t(loc, "rep.state.concluded", who=c.decided_by, date=_when(c.decided_at))
    else:
        text = t(loc, f"rep.state.{step}")
    if detail.archived_at:
        text += " " + t(loc, "rep.state.archived")
    return text


def risk_level(detail: CaseDetail, loc: str) -> str:
    """Only a fixed rule: the highest open flag severity, naming that flag (D-058)."""
    if detail.analyzed_at is None:
        return t(loc, "rep.risk.not_analyzed")
    top = highest_open_flag(detail)
    if top is None:
        return t(loc, "rep.risk.none")
    return t(
        loc,
        "rep.risk.level",
        sev=t(loc, f"sev.{top.severity}").capitalize(),
        rule=top.rule_id,
        title=top.title,
    )


def snapshot_lines(detail: CaseDetail, loc: str) -> list[str]:
    """3-4 lines from fixed templates; each cites the sources it speaks about."""
    if detail.analyzed_at is None:
        return [t(loc, "rep.not_analyzed")]
    lines = []
    declared = [c for c in detail.claims if c.claim_type == "declared_origin"]
    result = question_result(declared)
    values = _values_by_source(declared, loc)
    if result == "none":
        lines.append(t(loc, "rep.snap.origin_none"))
    elif result == "conflict":
        parts = "; ".join(
            t(loc, "rep.snap.value_sources", value=v, sources=", ".join(s)) for v, s in values
        )
        lines.append(t(loc, "rep.snap.origin_conflict", parts=parts))
    elif result == "one":
        v, s = values[0]
        lines.append(t(loc, "rep.snap.origin_one", value=v, sources=", ".join(s)))
    else:
        parts = "; ".join(
            t(loc, "rep.snap.value_sources", value=v, sources=", ".join(s)) for v, s in values
        )
        lines.append(t(loc, "rep.snap.origin_agree", n=len(declared), parts=parts))
    others = [
        word(loc, "claim", q)
        for q in MATRIX_QUESTIONS[1:]
        if question_result([c for c in detail.claims if c.claim_type == q]) == "conflict"
    ]
    lines.append(
        t(loc, "rep.snap.other_conflicts", names=", ".join(others))
        if others
        else t(loc, "rep.snap.no_other_conflicts")
    )
    open_flags = [f for f in detail.flags if f.status == "open"]
    if open_flags:
        unreviewed = sum(f.review_status == "unreviewed" for f in open_flags)
        lines.append(t(loc, "rep.snap.flags", n=len(open_flags), u=unreviewed))
    else:
        lines.append(t(loc, "rep.snap.no_flags"))
    if detail.conclusions:
        c = detail.conclusions[0]
        lines.append(
            t(
                loc,
                "rep.snap.concl",
                who=c.decided_by,
                date=_when(c.decided_at),
                country=c.country,
                kind=word(loc, "kind", c.origin_kind),
            )
        )
    else:
        lines.append(t(loc, "rep.snap.no_concl"))
    return lines


def _snapshot(detail: CaseDetail, loc: str) -> str:
    rows = [
        (t(loc, "rep.snap.status"), case_state(detail, loc)),
        (t(loc, "rep.snap.risk"), risk_level(detail, loc)),
    ]
    facts = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in rows)
    lines = "".join(f"<li>{esc(x)}</li>" for x in snapshot_lines(detail, loc))
    return (
        f'<div class="snapshot" data-testid="snapshot"><dl>{facts}</dl>'
        f"<ul>{lines}</ul>"
        f'<p class="muted small">{esc(t(loc, "rep.snap.how"))}</p></div>'
    )


def _who(rule_id: str, detail: CaseDetail, loc: str) -> str:
    party = RULE_ASKS.get(rule_id, "supplier")
    if party == "supplier":
        if detail.supplier:
            return t(loc, "rep.who.supplier", name=detail.supplier.legal_name)
        return t(loc, "rep.who.the_supplier")
    return t(loc, f"rep.who.{party}")


def _r005_gap(f: FlagOut, printed: dict[str, str], loc: str) -> str:
    """R005 in plain words: no cross-reference document links their part number to ours."""
    ids = f.inputs.get("product_identifiers") or []
    ours = ", ".join(printed.get(i, i) for i in ids) or t(loc, "rep.none")
    doc = f.evidence[0].label.split(" · ")[0] if f.evidence else ""
    return t(loc, "rep.act.r005", doc=doc, part=f.inputs.get("part_number", ""), ours=ours)


def action_rows(detail: CaseDetail, printed: dict[str, str], loc: str) -> list[dict]:
    """One row per open flag (most serious first) and per missing evidence type."""
    rows = []
    open_flags = sorted(
        (f for f in detail.flags if f.status == "open"),
        key=lambda f: (SEVERITY_RANK.get(f.severity, 9), f.rule_id),
    )
    for f in open_flags:
        gap = f"{f.rule_id} · {f.title}"
        detail_line = ""
        action = f.suggested_action
        if f.rule_id == "R005" and f.inputs.get("part_number"):
            gap = f"{f.rule_id} · {_r005_gap(f, printed, loc)}"
            action = t(loc, "rep.act.r005_action")
            ids = f.inputs.get("product_identifiers") or []
            detail_line = t(loc, "rep.act.normalised", ids=", ".join(ids))
        state = word(loc, "review", f.review_status)
        if f.review_status == "needs_info":
            state += " · " + _asked_text(f, loc)
        rows.append(
            {
                "gap": gap,
                "detail": detail_line,
                "impact": f"{t(loc, f'sev.{f.severity}').capitalize()} · "
                f"{word(loc, 'dim', f.dimension)}",
                "action": action,
                "who": _who(f.rule_id, detail, loc),
                "state": state,
                "severity": f.severity,
            }
        )
    completeness = next((d for d in detail.dimensions if d.key == "evidence_completeness"), None)
    for m in completeness.inputs.get("missing", []) if completeness else []:
        recommended = m in RECOMMENDED_TYPES
        rows.append(
            {
                "gap": t(loc, "rep.act.missing", type=word(loc, "evtype", m)),
                "detail": "",
                "impact": t(loc, f"rep.act.impact_{m}" if m == "bom" else "rep.act.impact_rec")
                if recommended
                else t(loc, "rep.act.impact_needed"),
                "action": t(loc, "rep.act.request_rec" if recommended else "rep.act.request"),
                "who": _who("", detail, loc),
                "state": t(loc, "rep.act.missing_state"),
                "severity": "info" if recommended else "medium",
            }
        )
    return rows


def _actions(detail: CaseDetail, summary: ReportSummary, printed: dict[str, str], loc: str):
    rows = action_rows(detail, printed, loc)
    if not rows:
        body = f'<p class="muted">{esc(t(loc, "rep.actions.none"))}</p>'
    else:
        head = _head(
            loc, "rep.th.gap", "rep.th.impact", "rep.th.action", "rep.th.ask", "rep.th.state"
        )
        body = (
            f'<table class="actions">{head}<tbody>'
            + "".join(
                f'<tr class="row-{esc(r["severity"])}"><td>{esc(r["gap"])}'
                + (
                    f'<br><span class="muted small">{esc(r["detail"])}</span>'
                    if r["detail"]
                    else ""
                )
                + f"</td><td>{esc(r['impact'])}</td><td>{esc(r['action'])}</td>"
                f"<td>{esc(r['who'])}</td><td>{esc(r['state'])}</td></tr>"
                for r in rows
            )
            + "</tbody></table>"
        )
    other = gaps_for(detail, summary, loc, skip_actions=True)
    if other:
        body += f"<h3>{esc(t(loc, 'rep.actions.other'))}</h3>" + _list(other, "")
    return body


def _matrix(detail: CaseDetail, loc: str) -> str:
    if detail.analyzed_at is None:
        return f'<p class="muted">{esc(t(loc, "rep.not_analyzed"))}</p>'
    rows = []
    for q in MATRIX_QUESTIONS:
        group = [c for c in detail.claims if c.claim_type == q]
        result = question_result(group)
        values = "".join(
            f"<li><strong>{esc(v)}</strong> — {esc(', '.join(s))}</li>"
            for v, s in _values_by_source(group, loc)
        )
        cell = f'<ul class="plain">{values}</ul>' if values else esc(t(loc, "rep.claims.no_source"))
        rows.append(
            f"<tr><td>{esc(word(loc, 'claim', q))}</td><td>{cell}</td>"
            f'<td><span class="pill {RESULT_CSS[result]}">{esc(t(loc, f"rep.matrix.{result}"))}'
            "</span></td></tr>"
        )
    head = _head(loc, "rep.th.question", "rep.th.stated", "rep.th.result")
    note = f'<p class="muted">{esc(t(loc, "rep.matrix.note"))}</p>'
    return f'{note}<table class="matrix">{head}<tbody>{"".join(rows)}</tbody></table>'


RESULT_CSS = {"agree": "good", "conflict": "bad", "one": "", "none": ""}


def rule_result(rule_id: str, detail: CaseDetail, loc: str) -> str:
    """What one rule found in this case: not fired, open (review states) or resolved (why)."""
    if detail.analyzed_at is None:
        return t(loc, "rep.rr.not_run")
    mine = [f for f in detail.flags if f.rule_id == rule_id]
    if not mine:
        return t(loc, "rep.rr.not_fired")
    open_flags = [f for f in mine if f.status == "open"]
    parts = []
    if open_flags:
        states = ", ".join(sorted({word(loc, "review", f.review_status) for f in open_flags}))
        parts.append(t(loc, "rep.rr.open", n=len(open_flags), states=states))
    resolved = [f for f in mine if f.status == "resolved"]
    if resolved:
        why = ", ".join(
            sorted({word(loc, "resolved", f.resolved_reason or "unknown") for f in resolved})
        )
        parts.append(t(loc, "rep.rr.resolved", n=len(resolved), why=why))
    return " · ".join(parts)


def _rule_results(detail: CaseDetail, loc: str) -> str:
    rows = []
    for r in RULES:
        name, description, _ = rule_text(r, loc)
        result = rule_result(r.rule_id, detail, loc)
        fired = any(f.rule_id == r.rule_id for f in detail.flags)
        rows.append(
            f'<tr class="{"" if fired else "quiet"}"><td>{esc(r.rule_id)} v{esc(r.version)}</td>'
            f'<td>{esc(name)}<br><span class="muted small">{esc(description)}</span></td>'
            f"<td>{esc(result)}</td></tr>"
        )
    head = _head(loc, "rep.th.rule", "rep.th.name", "rep.th.result")
    return f"<table>{head}<tbody>{''.join(rows)}</tbody></table>"


STYLE = """
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1d2433;max-width:980px;
margin:0 auto;padding:24px;line-height:1.45;font-size:14px}
h1{font-size:22px;margin:4px 0 8px}
h2{font-size:17px;border-bottom:2px solid #d8dde6;padding-bottom:4px;
margin-top:28px}h3{font-size:14px;margin:16px 0 6px}
table{border-collapse:collapse;width:100%;margin:6px 0 12px}th,td{border:1px solid #d8dde6;
padding:5px 7px;text-align:left;vertical-align:top}th{background:#f2f4f8}
.demo{background:#fff4d6;border:1px solid #e5c56b;padding:6px 10px;font-weight:600}
.oneline{color:#5c6577;font-size:13px;margin:6px 0 0}
.caveat,.caveat-inline{background:#eef3ff;border-left:4px solid #3b5bdb;padding:8px 12px}
.muted{color:#5c6577}.small{font-size:12px}.mono{font-family:Consolas,monospace;font-size:12px}
.cite{color:#3b5bdb;font-size:12px}.bad{color:#b42318}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;background:#eef0f4}
.warn-box{background:#fef0c7;border-left:4px solid #b54708;padding:6px 10px}
.pill.good{background:#dcfae6}.pill.warn{background:#fef0c7}.pill.bad{background:#fee4e2}
.snapshot{border:1px solid #d8dde6;border-radius:6px;padding:10px 14px;background:#fafbfc}
.snapshot ul{margin:8px 0 4px;padding-left:20px}
.actions .row-high td:first-child{border-left:4px solid #b42318}
.actions .row-medium td:first-child{border-left:4px solid #dc6803}
.actions .row-low td:first-child{border-left:4px solid #3b5bdb}
ul.plain{list-style:none;margin:0;padding:0}tr.quiet td{color:#5c6577}
.flag{border:1px solid #d8dde6;border-left-width:5px;padding:4px 12px;margin:10px 0}
.sev-high{border-left-color:#b42318}.sev-medium{border-left-color:#dc6803}
.sev-low{border-left-color:#3b5bdb}.sev-info{border-left-color:#98a2b3}
details summary{cursor:pointer;color:#3b5bdb}
.appendix{margin-top:36px;border-top:3px double #d8dde6}
.appendix h2{font-size:15px}
dl{display:grid;grid-template-columns:max-content 1fr;gap:2px 14px;margin:0}
dt{font-weight:600}dd{margin:0}
q{quotes:"“" "”"}
@media screen and (max-width:640px){body{padding:12px}table{display:block;overflow-x:auto}}
@media print{body{padding:0;font-size:10.5px;max-width:none}.print-hint{display:none}
h2,h3{break-after:avoid}thead{display:table-header-group}
tr,.flag,.snapshot,li{break-inside:avoid}.appendix{break-before:page}
th{background:#f2f4f8!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def render_case_report(
    detail: CaseDetail,
    summary: ReportSummary,
    events: list[CaseEvent],
    generated_at: datetime,
    loc: str = DEFAULT_LOCALE,
    printed: dict[str, str] | None = None,
) -> str:
    """The whole page (D-058): what a reader needs first, the technical detail last."""
    printed = printed or {}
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
    # Short header facts under the title: who and what this review is about.
    subject = (
        f'<p class="muted">{esc(t(loc, "rep.fact.supplier"))}: {esc(supplier)} · '
        f"{esc(t(loc, 'rep.fact.product'))}: {esc(product)} · "
        f"{esc(t(loc, 'rep.fact.generated'))}: {esc(generated)}</p>"
    )
    main = [
        ("snapshot", "rep.sec.snapshot", _snapshot(detail, loc)),
        ("actions", "rep.sec.actions", _actions(detail, summary, printed, loc)),
        ("sources-say", "rep.sec.matrix", _matrix(detail, loc)),
        ("conclusion", "rep.sec.conclusion", _conclusion(detail, loc)),
        ("flags", "rep.sec.flags", _flags(detail, loc)),
        ("rules", "rep.sec.rule_results", _rule_results(detail, loc)),
    ]
    appendix = [
        ("summary", "rep.sec.summary", _summary(summary, loc)),
        ("facts", "rep.sec.facts", facts),
        ("dashboard", "rep.sec.dashboard", _dimensions(detail, loc)),
        ("statements", "rep.sec.claims", _claims(detail, loc)),
        ("sources", "rep.sec.sources", _sources(detail, loc)),
        ("audit-trail", "rep.sec.history", _timeline(events, loc)),
    ]

    def block(items) -> str:
        return "".join(
            f'<section id="{sid}"><h2>{esc(t(loc, key))}</h2>{content}</section>'
            for sid, key, content in items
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
        f"{subject}"
        f'<p class="oneline" data-testid="disclaimer">{esc(t(loc, "rep.oneline"))}</p>'
        f'<p class="print-hint muted small">{esc(t(loc, "rep.print_hint"))}</p>'
        f"{block(main)}"
        f'<div class="appendix"><h2>{esc(t(loc, "rep.sec.appendix"))}</h2>'
        f'<p class="muted">{esc(t(loc, "rep.appendix.note"))}</p>{block(appendix)}</div>'
        f'<p class="caveat" data-testid="caveat">{caveat}</p>'
        "</body></html>"
    )
