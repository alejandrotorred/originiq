"""Building blocks for rules: the facts a rule reads and the findings it returns.

Rules are plain functions over plain data (no database, no clock, no LLM), so each
one can be unit-tested with a few hand-made facts. app/services/flags.py loads the
facts for a case, runs every enabled rule and stores the findings as flags.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from app.i18n import Msg

# ---------------------------------------------------------------- facts (rule input)


@dataclass(frozen=True)
class Place:
    """Where a fact was found: enough to open the source at the right spot."""

    label: str  # "case3_invoice.pdf · page 1" or "suppliers.csv · row 5"
    document_id: Any = None
    extraction_id: Any = None
    source_record_id: Any = None
    page: int | None = None
    span_start: int | None = None
    span_end: int | None = None
    excerpt: str | None = None


@dataclass(frozen=True)
class ClaimFact:
    """One origin claim (see app/services/claims.py)."""

    claim_type: str
    value: str
    source_kind: str  # "document" | "master_data"
    asserted_by: str
    place: Place
    value_as_printed: str | None = None
    asserted_on: date | None = None


@dataclass(frozen=True)
class FieldFact:
    """One field read from a document, with its review state."""

    extraction_id: Any
    field_name: str
    raw_value: str
    value: str | None  # correction if any, else machine reading; None = not usable
    confidence: Decimal
    review_status: str
    place: Place
    details: dict[str, Any] | None = None


@dataclass(frozen=True)
class DocFact:
    id: Any
    file_name: str
    doc_type: str
    fields: tuple[FieldFact, ...] = ()

    def first(self, field_name: str) -> FieldFact | None:
        """The first usable field with this name (None if absent or rejected)."""
        return next(
            (f for f in self.fields if f.field_name == field_name and f.value is not None), None
        )


@dataclass(frozen=True)
class CaseFacts:
    check_date: date
    supplier_role: str | None = None
    supplier_names: frozenset[str] = frozenset()  # normalised legal name + aliases
    product_sku: str | None = None
    product_identifiers: frozenset[str] = frozenset()  # normalised SKU / MPN / GTIN
    product_place: Place | None = None
    claims: tuple[ClaimFact, ...] = ()
    documents: tuple[DocFact, ...] = ()
    # Match decisions per part-number extraction id: "confirmed" / "pending" / "rejected".
    part_matches: dict[Any, str] = field(default_factory=dict)

    def claims_of(self, claim_type: str, source_kind: str | None = None) -> list[ClaimFact]:
        return [
            c
            for c in self.claims
            if c.claim_type == claim_type and (source_kind is None or c.source_kind == source_kind)
        ]


# ---------------------------------------------------------------- findings (rule output)


@dataclass(frozen=True)
class EvidenceRef:
    place: Place
    note: Msg  # what this evidence shows, e.g. "declares origin DE"


@dataclass
class Finding:
    key: str  # identifies the same finding across runs, e.g. "case" or "doc:<id>"
    title: Msg  # a message, so it can be shown in English or Spanish (app/i18n)
    explanation: Msg
    evidence: list[EvidenceRef]
    inputs: dict[str, Any] = field(default_factory=dict)
    document_id: Any = None
    severity: str | None = None  # overrides the rule's default severity when set


@dataclass(frozen=True)
class Rule:
    rule_id: str
    version: str  # bump when the logic changes
    name: str
    severity: str  # "info" | "low" | "medium" | "high"
    dimension: str
    description: str  # when it fires, in plain words
    suggested_action: str
    check: Callable[[CaseFacts, dict[str, Any]], list[Finding]]
    default_params: dict[str, Any] = field(default_factory=dict)
    # Input keys that change on their own with time (e.g. check_date). They are left out
    # when deciding whether a flag still shows what the person decided on (D-046).
    volatile_inputs: frozenset[str] = frozenset()
