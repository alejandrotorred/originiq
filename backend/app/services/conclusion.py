"""The analyst's conclusion on a case: a person records the origin, the system only keeps it.

This is the only code path that writes an `establish_origin` decision (D-047). It is a
review_decision with target_type "case", append-only: a new conclusion replaces the
previous one on screen, and every earlier one stays in the history.

What is saved (review_decision.payload):
- country (ISO alpha-2), origin kind (non-preferential / preferential), framework
  (the trade agreement, required for preferential origin), jurisdiction, valid until;
- the evidence the person chose, copied (claim type, value, source, excerpt): claims are
  rebuilt on every analysis (D-022), so their ids cannot be kept;
- the high-severity flags still open at that moment.

Checks, all of them about the record being complete, none about the answer being right:
- at least one piece of evidence, chosen from the case's current statements;
- a note when high flags are still open, or when no chosen evidence states the country.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AuditLog,
    CaseEvent,
    InvestigationCase,
    OriginClaim,
    ReviewDecision,
    RiskFlag,
)
from app.services.cases import CaseProblem
from app.services.flags import place_of
from app.services.normalize import EU, is_eu, normalize_country

ORIGIN_KINDS = ("non_preferential", "preferential")


@dataclass(frozen=True)
class ConclusionInput:
    country: str
    origin_kind: str
    claim_ids: list[uuid.UUID]
    framework: str | None = None
    valid_until: date | None = None
    note: str | None = None


def _problem(code: str, message: str) -> CaseProblem:
    return CaseProblem(code, message, 422)


def open_high_flags(session: Session, case: InvestigationCase) -> list[RiskFlag]:
    return list(
        session.scalars(
            select(RiskFlag)
            .where(
                RiskFlag.case_id == case.id,
                RiskFlag.status == "open",
                RiskFlag.severity == "high",
            )
            .order_by(RiskFlag.rule_id)
        )
    )


def _evidence_copy(claim: OriginClaim) -> dict[str, Any]:
    place = place_of(claim.source_record)
    return {
        "claim_type": claim.claim_type,
        "value": claim.value,
        "origin_kind": claim.origin_kind,
        "preference_agreement": claim.preference_agreement,
        "value_as_printed": claim.value_as_printed,
        "asserted_by": claim.asserted_by,
        "source_record_id": str(claim.source_record_id),
        "document_id": str(place.document_id) if place.document_id else None,
        "label": place.label,
        "excerpt": place.excerpt,
    }


def record_conclusion(
    session: Session, case: InvestigationCase, data: ConclusionInput, actor: str
) -> ReviewDecision:
    """Check the conclusion is complete, then save it, audit it and add it to the history."""
    # "EU" is a valid answer only for preferential origin (D-048).
    preferential = data.origin_kind == "preferential"
    if is_eu(data.country or "") and not preferential:
        raise _problem("eu_not_preferential", "EU is only valid for preferential origin.")
    country = EU if is_eu(data.country or "") else normalize_country(data.country or "")
    if country is None:
        raise _problem("bad_country", "Give the country as an ISO code or a country name.")
    if data.origin_kind not in ORIGIN_KINDS:
        raise _problem("bad_origin_kind", "Origin kind is non_preferential or preferential.")
    framework = (data.framework or "").strip() or None
    if data.origin_kind == "preferential" and not framework:
        raise _problem(
            "framework_required",
            "Preferential origin is always under an agreement: name it (e.g. EU-Japan EPA).",
        )
    today = case.check_date or date.today()
    if data.valid_until and data.valid_until < today:
        raise _problem("valid_until_past", "'Valid until' must not be before the check date.")

    wanted = list(dict.fromkeys(data.claim_ids))
    if not wanted:
        raise _problem("evidence_required", "Choose at least one piece of evidence.")
    chosen = session.scalars(
        select(OriginClaim)
        .where(OriginClaim.case_id == case.id, OriginClaim.id.in_(wanted))
        .options(selectinload(OriginClaim.source_record))
    ).all()
    if len(chosen) != len(wanted):
        raise _problem(
            "unknown_evidence",
            "Some evidence is no longer in this case (re-analysed). Reload and choose again.",
        )
    order = {cid: i for i, cid in enumerate(wanted)}
    chosen = sorted(chosen, key=lambda c: order[c.id])

    high = open_high_flags(session, case)
    # Evidence backs the country only when it is about the same kind of origin: a
    # preferential statement does not back a non-preferential conclusion, and back (D-048).
    backed = any(
        c.value == country and (c.origin_kind == "preferential") == preferential for c in chosen
    )
    note = (data.note or "").strip() or None
    if not note and (high or not backed):
        reasons = []
        if high:
            reasons.append("high-severity flags are still open")
        if not backed:
            kind = "preferential" if preferential else "non-preferential"
            reasons.append(f"none of the chosen evidence states {country} as {kind} origin")
        raise _problem("note_required", f"Add a note: {' and '.join(reasons)}.")

    payload = {
        "country": country,
        "origin_kind": data.origin_kind,
        "framework": framework,
        "jurisdiction": case.jurisdiction,
        "valid_until": data.valid_until.isoformat() if data.valid_until else None,
        "evidence": [_evidence_copy(c) for c in chosen],
        "open_high_flags": [
            {"rule_id": f.rule_id, "title": f.title, "review_status": f.review_status} for f in high
        ],
    }
    decision = ReviewDecision(
        workspace_id=case.workspace_id,
        case_id=case.id,
        target_type="case",
        target_id=case.id,
        decision="establish_origin",
        note=note,
        payload=payload,
        decided_by=actor,
        created_at=datetime.now(UTC),
    )
    session.add(decision)
    session.add(
        AuditLog(
            workspace_id=case.workspace_id,
            actor=actor,
            action="case.conclusion",
            entity_type="investigation_case",
            entity_id=case.id,
            before=None,
            after={**payload, "note": note},
        )
    )
    session.add(
        CaseEvent(
            case_id=case.id,
            type="case.conclusion",
            payload={"country": country, "origin_kind": data.origin_kind, "actor": actor},
            created_at=datetime.now(UTC),
        )
    )
    session.commit()
    return decision


def case_conclusions(session: Session, case: InvestigationCase) -> list[ReviewDecision]:
    """Every conclusion recorded on the case, newest first (the first one is current)."""
    return list(
        session.scalars(
            select(ReviewDecision)
            .where(
                ReviewDecision.case_id == case.id,
                ReviewDecision.target_type == "case",
                ReviewDecision.decision == "establish_origin",
            )
            .order_by(ReviewDecision.created_at.desc(), ReviewDecision.id)
        )
    )


def current_statements(session: Session, case: InvestigationCase) -> set[tuple[str, str, str]]:
    """(claim type, value, source record) of every statement in the case right now.

    Used to say whether a conclusion's evidence is still there after a re-analysis.
    """
    rows = session.execute(
        select(OriginClaim.claim_type, OriginClaim.value, OriginClaim.source_record_id).where(
            OriginClaim.case_id == case.id
        )
    )
    return {(t, v, str(s)) for t, v, s in rows}
