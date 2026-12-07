"""Text the backend writes, in English or Spanish (D-041).

The rules do not build finished sentences. They return a message: a key plus the
values to fill in, e.g. Msg("r006.expired.title", file="cert.pdf", valid_to="2026-01-31").
The flag stores that message as JSON next to the English text. When a page asks for
Spanish, the API fills the Spanish template with the same values (render()).

A value can be text, a number, a list (joined with ", ") or another message (rendered
in the same language), so small pieces such as "not understood" translate too.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from app.i18n.messages import MESSAGES, RULE_TEXT_ES

LOCALES = ("en", "es")
DEFAULT_LOCALE = "en"


@dataclass(frozen=True)
class Msg:
    key: str
    params: Mapping[str, Any] = field(default_factory=dict)

    def __init__(self, key: str, **params: Any) -> None:
        if key not in MESSAGES["en"]:
            raise KeyError(f"Unknown message key: {key}")
        object.__setattr__(self, "key", key)
        object.__setattr__(self, "params", params)

    def render(self, locale: str = DEFAULT_LOCALE) -> str:
        return render(self, locale)

    def __str__(self) -> str:
        return self.render(DEFAULT_LOCALE)

    def to_json(self) -> dict[str, Any]:
        """Plain JSON for the database: {"key": ..., "params": {...}}."""
        return {"key": self.key, "params": {k: _to_json(v) for k, v in self.params.items()}}


def _to_json(value: Any) -> Any:
    if isinstance(value, Msg):
        return value.to_json()
    if isinstance(value, dict) and "key" in value:  # a message already stored as JSON
        return value
    if isinstance(value, list | tuple):
        return [_to_json(v) for v in value]
    if value is None or isinstance(value, bool | int | float | str):
        return value
    return str(value)  # Decimal, date, UUID: stored as their text


def _value(value: Any, locale: str) -> str:
    if isinstance(value, Msg):
        return value.render(locale)
    if isinstance(value, dict) and "key" in value:  # a message read back from JSON
        return render(value, locale)
    if isinstance(value, list | tuple):
        return ", ".join(_value(v, locale) for v in value)
    return str(value)


def render(message: "Msg | Mapping[str, Any]", locale: str = DEFAULT_LOCALE) -> str:
    """Fill the message's template in this language (English if the key has no
    translation). Works on a Msg or on its stored JSON."""
    if isinstance(message, Msg):
        key, params = message.key, message.params
    else:
        key, params = message["key"], message.get("params") or {}
    template = MESSAGES.get(locale, {}).get(key) or MESSAGES[DEFAULT_LOCALE][key]
    return template.format_map({k: _value(v, locale) for k, v in params.items()})


def t(locale: str, key: str, **params: Any) -> str:
    """Shortcut: the text for a key in this language, e.g. t("es", "report.title")."""
    return Msg(key, **params).render(locale)


# Place labels are built as "<file> · page <n>" or "<file> · row <n>" (flags.place_of).
_PLACE = re.compile(r" · (page|row) (\d+)$")


def localize_label(label: str | None, locale: str) -> str | None:
    """ "cert.pdf · page 1" -> "cert.pdf · página 1". File names are left as they are."""
    if not label or locale == DEFAULT_LOCALE:
        return label
    return _PLACE.sub(lambda m: " · " + t(locale, f"place.{m[1]}", n=m[2]), label)


def localized(stored_text: str, message: "Msg | Mapping[str, Any] | None", locale: str) -> str:
    """Text to show for a stored row: the saved English, or the message in another
    language. Rows saved before messages existed (message is None) stay English."""
    if locale == DEFAULT_LOCALE or not message:
        return stored_text
    return render(message, locale)


def pick_locale(accept_language: str | None) -> str:
    """The first supported language in an Accept-Language header, else English.

    "es-ES,es;q=0.9,en;q=0.8" -> "es". Weights are not re-sorted: browsers and our
    frontend already list the preferred language first.
    """
    for part in (accept_language or "").split(","):
        primary = part.split(";")[0].strip().split("-")[0].lower()
        if primary in LOCALES:
            return primary
    return DEFAULT_LOCALE


def _error_pattern(template: str) -> re.Pattern[str]:
    """ "The PDF has more than {n} pages." -> a regex that captures n."""
    parts = re.split(r"\{(\w+)\}", template)
    regex = "".join(
        f"(?P<{part}>.+?)" if i % 2 else re.escape(part) for i, part in enumerate(parts)
    )
    return re.compile(regex)


# Every "err." message, matched against the English text an error carries.
_ERRORS = [
    (key, _error_pattern(text)) for key, text in MESSAGES["en"].items() if key.startswith("err.")
]


def error_text(message: str, locale: str) -> str:
    """An API error message in this language. Errors are raised with English text; a
    message with an "err." template is translated, any other stays English."""
    if locale == DEFAULT_LOCALE:
        return message
    for key, pattern in _ERRORS:
        if m := pattern.fullmatch(message):
            return t(locale, key, **m.groupdict())
    return message


def rule_text(rule: Any, locale: str) -> tuple[str, str, str]:
    """A rule's (name, description, suggested action) in this language."""
    if locale == "es" and rule.rule_id in RULE_TEXT_ES:
        return RULE_TEXT_ES[rule.rule_id]
    return rule.name, rule.description, rule.suggested_action
