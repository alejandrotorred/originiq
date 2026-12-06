"""Ask a model for JSON and accept it only if it passes every check.

The loop (docs/04-architecture.md §5):
1. call the model with the JSON schema of the expected answer;
2. parse the text with Pydantic (invalid JSON or wrong shape -> rejected);
3. run the caller's extra checks (e.g. "every citation id exists");
4. if rejected, call once more and tell the model exactly what was wrong;
5. still rejected -> return ok=False; the caller uses its deterministic fallback.

Nothing a model writes is used unless it passed all of this.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal

from pydantic import BaseModel, ValidationError

from app.llm.client import LLMClient, LLMError

MAX_ATTEMPTS = 2  # first try + one retry


@dataclass
class StructuredResult[T: BaseModel]:
    ok: bool
    value: T | None = None
    attempts: int = 0
    errors: list[str] = field(default_factory=list)  # why each rejected attempt failed
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_estimate: Decimal = Decimal("0")


def strip_fences(text: str) -> str:
    """Models often wrap JSON in ```json fences; remove them before parsing."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    return text.strip()


def _add(a: int | None, b: int | None) -> int | None:
    return None if a is None and b is None else (a or 0) + (b or 0)


def generate_structured[T: BaseModel](
    client: LLMClient,
    system: str,
    user: str,
    schema: type[T],
    check: Callable[[T], list[str]] = lambda _: [],
) -> StructuredResult[T]:
    result: StructuredResult[T] = StructuredResult(ok=False)
    json_schema = schema.model_json_schema()
    prompt = user
    for _ in range(MAX_ATTEMPTS):
        result.attempts += 1
        try:
            reply = client.complete(system, prompt, json_schema)
        except LLMError as exc:
            # The provider is down: retrying straight away rarely helps; fall back now.
            result.errors.append(str(exc))
            return result
        result.tokens_in = _add(result.tokens_in, reply.tokens_in)
        result.tokens_out = _add(result.tokens_out, reply.tokens_out)
        result.cost_estimate += reply.cost_estimate
        try:
            value = schema.model_validate_json(strip_fences(reply.text))
            problems = check(value)
        except ValidationError as exc:
            value, problems = None, [_short(exc)]
        if not problems:
            result.ok, result.value = True, value
            return result
        result.errors.append("; ".join(problems))
        prompt = (
            f"{user}\n\nYour previous answer was rejected for these reasons:\n"
            + "\n".join(f"- {p}" for p in problems)
            + "\nAnswer again with corrected JSON only."
        )
    return result


def _short(exc: ValidationError) -> str:
    """A compact, model-readable summary of what failed schema validation."""
    parts = []
    for err in exc.errors()[:5]:
        where = ".".join(str(p) for p in err["loc"]) or "answer"
        parts.append(f"{where}: {err['msg']}")
    return "Answer did not match the schema: " + json.dumps(parts)
