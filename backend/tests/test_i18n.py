"""Backend text in English and Spanish (D-041): catalog, messages, language choice."""

from datetime import date
from string import Formatter

import pytest

from app.i18n import Msg, localized, pick_locale, render, rule_text
from app.i18n.messages import EN, ES, RULE_TEXT_ES
from app.rules.base import CaseFacts, ClaimFact, Place
from app.rules.definitions import RULES, RULES_BY_ID


def placeholders(template: str) -> set[str]:
    return {name for _, name, _, _ in Formatter().parse(template) if name}


def test_spanish_has_every_key_with_the_same_placeholders():
    assert ES.keys() == EN.keys()
    for key in EN:
        assert placeholders(ES[key]) == placeholders(EN[key]), key


def test_every_template_renders_in_both_languages():
    for key in EN:
        values = {name: "X" for name in placeholders(EN[key])}
        for locale in ("en", "es"):
            assert "{" not in Msg(key, **values).render(locale), (key, locale)


def test_every_rule_has_spanish_name_description_and_action():
    assert RULE_TEXT_ES.keys() == RULES_BY_ID.keys()
    for rule in RULES:
        assert all(rule_text(rule, "es")), rule.rule_id
        assert rule_text(rule, "en") == (rule.name, rule.description, rule.suggested_action)


def test_unknown_key_fails_at_once():
    with pytest.raises(KeyError):
        Msg("no.such.key")


def test_nested_messages_and_lists_render_in_the_same_language():
    note = Msg(
        "ev.bom_line_missing", line=3, missing=[Msg("bom.no.origin"), Msg("bom.no.quantity")]
    )
    assert note.render("en") == "line 3: no origin, no quantity"
    assert note.render("es") == "línea 3: sin origen, sin cantidad"


def test_stored_json_renders_like_the_message():
    msg = Msg("r002.title", values=["CN", "DE"])
    assert (
        render(msg.to_json(), "es")
        == msg.render("es")
        == ("Los documentos declaran orígenes distintos: CN, DE")
    )


def test_localized_keeps_saved_english_and_old_rows():
    msg = Msg("r001.title").to_json()
    assert localized("saved text", msg, "en") == "saved text"
    assert localized("saved text", msg, "es") == "Ningún documento declara un origen"
    assert localized("saved text", None, "es") == "saved text"  # saved before D-041


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, "en"),
        ("", "en"),
        ("es", "es"),
        ("es-ES,es;q=0.9,en;q=0.8", "es"),
        ("en-GB,en;q=0.9", "en"),
        ("fr-FR, es;q=0.5", "es"),
        ("fr-FR", "en"),
        ("*", "en"),
    ],
)
def test_pick_locale(header, expected):
    assert pick_locale(header) == expected


def test_rule_finding_in_spanish_keeps_values_and_english_wording():
    place = Place("cert.pdf · page 1", document_id="d1")
    facts = CaseFacts(
        date(2026, 12, 1),
        claims=(
            ClaimFact("declared_origin", "CN", "document", "Supplier X", place, "P.R. China"),
            ClaimFact("declared_origin", "DE", "document", "Supplier Y", place),
        ),
    )
    (finding,) = RULES_BY_ID["R002"].check(facts, {})
    assert str(finding.title) == "Documents declare different origins: CN, DE"
    assert finding.explanation.render("es") == (
        "2 declaraciones de origen en los documentos nombran 2 países distintos (CN, DE). "
        "Como mucho una puede ser correcta para el mismo producto."
    )
    notes = [ev.note.render("es") for ev in finding.evidence]
    assert notes == [
        "Supplier X declara origen CN (impreso «P.R. China»)",
        "Supplier Y declara origen DE",
    ]
