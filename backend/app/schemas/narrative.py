"""Narrative schemas: the shape an LLM must answer in, and the API response.

NarrativeDraft is both the LLM output schema and the template's output, so the same
checks run on both (app/services/narrative.py: check_draft).
"""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

REQUIRED_CAVEAT = "not a legal origin determination"


class Statement(BaseModel):
    """One sentence of the narrative and the evidence ids that support it."""

    text: str = Field(min_length=1, max_length=400)
    citations: list[str] = Field(min_length=1, max_length=12)


class NarrativeDraft(BaseModel):
    statements: list[Statement] = Field(min_length=1, max_length=12)
    # Things the evidence cannot answer ("insufficient evidence" topics); no citations.
    insufficient_evidence: list[str] = Field(default_factory=list, max_length=8)
    caveat: str = Field(min_length=1, max_length=300)


class EvidenceRefOut(BaseModel):
    """What a citation id points at (snapshot taken when the narrative was made)."""

    id: str
    kind: str  # "claim" | "flag" | "rules"
    text: str
    label: str | None = None
    document_id: uuid.UUID | None = None
    extraction_id: uuid.UUID | None = None
    page: int | None = None
    flag_id: uuid.UUID | None = None


class NarrativeOut(BaseModel):
    id: uuid.UUID
    method: str  # "llm" | "template"
    provider: str
    model: str | None
    prompt_version: str
    prompt_hash: str | None
    attempts: int
    tokens_in: int | None
    tokens_out: int | None
    cost_estimate: Decimal
    fallback_reason: str | None
    created_at: datetime
    created_by: str
    statements: list[Statement]
    insufficient_evidence: list[str]
    caveat: str
    evidence: list[EvidenceRefOut]


class NarrativeStateOut(BaseModel):
    """GET result: the latest narrative (if any) and what the next one would use."""

    llm_provider: str
    llm_available: bool
    llm_unavailable_reason: str | None
    narrative: NarrativeOut | None
