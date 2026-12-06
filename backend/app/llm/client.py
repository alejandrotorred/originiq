"""The LLMClient interface and the default "no LLM" client.

An adapter only has to turn (system prompt, user prompt) into text. Everything that
makes the answer safe to show (schema, citation checks, retry, fallback) lives
outside the adapter, in structured.py and the narrative service, so every provider
gets the same checks.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from app.config import Settings, get_settings


class LLMError(Exception):
    """The provider could not answer (not running, timeout, bad HTTP reply...)."""


@dataclass(frozen=True)
class LLMReply:
    text: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_estimate: Decimal = Decimal("0")  # 0 for local models


class LLMClient(Protocol):
    provider: str  # "none", "ollama", ...
    model: str | None
    available: bool  # False -> callers use the deterministic template instead
    unavailable_reason: str | None

    def complete(self, system: str, user: str, json_schema: dict | None = None) -> LLMReply:
        """Send one prompt; return the raw text. Raises LLMError on failure."""
        ...


class NoLLM:
    """The default: no model at all. The app works fully without one (D-008)."""

    provider = "none"
    model = None
    available = False

    def __init__(self, reason: str = "No LLM is configured (LLM_PROVIDER=none)."):
        self.unavailable_reason = reason

    def complete(self, system: str, user: str, json_schema: dict | None = None) -> LLMReply:
        raise LLMError(self.unavailable_reason)


def get_llm_client(settings: Settings | None = None) -> LLMClient:
    """Build the client named by LLM_PROVIDER. Unknown names fall back to NoLLM."""
    settings = settings or get_settings()
    provider = settings.llm_provider.strip().lower()
    if provider in ("", "none"):
        return NoLLM()
    if provider == "ollama":
        from app.llm.ollama import OllamaClient

        return OllamaClient(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout=settings.llm_timeout_seconds,
        )
    return NoLLM(f"LLM provider '{settings.llm_provider}' is not supported; using the template.")
