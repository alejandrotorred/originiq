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


# ---------------------------------------------------------------- part 2 (D-041)


def test_every_error_template_matches_text_raised_in_the_code():
    """The error table translates by English text, so each template must still exist
    in the code (a changed message would silently stay English)."""
    from pathlib import Path

    source = " ".join(p.read_text(encoding="utf-8") for p in Path("app").rglob("*.py"))
    source = source.replace(" (" + chr(10), " ")  # tolerate wrapped string literals
    for key, text in EN.items():
        if key.startswith("err."):
            fixed = text.split("{")[0]  # the part before the first placeholder
            assert fixed in source, key


def test_error_text_fills_values_and_leaves_unknown_errors_alone():
    from app.i18n import error_text

    assert error_text("The PDF has more than 50 pages.", "es") == "El PDF tiene más de 50 páginas."
    assert error_text("Flag not found", "es") == "No se encontró la alerta"
    assert error_text("Flag not found", "en") == "Flag not found"
    assert error_text("Something nobody wrote down", "es") == "Something nobody wrote down"


def test_place_labels_translate_page_and_row_only():
    from app.i18n import localize_label

    assert localize_label("cert.pdf · page 2", "es") == "cert.pdf · página 2"
    assert localize_label("suppliers.csv · row 5", "es") == "suppliers.csv · fila 5"
    assert localize_label("cert.pdf · page 2", "en") == "cert.pdf · page 2"
    assert localize_label("my page notes.pdf", "es") == "my page notes.pdf"
    assert localize_label(None, "es") is None


def test_extraction_notes_in_spanish():
    from app.services.doc_extract import read_country, read_date

    ambiguous = read_date("03/04/2026", "Date")
    assert str(ambiguous.reason) == (
        '"03/04/2026" could be day/month or month/day. Read as day/month (2026-04-03); '
        "please check."
    )
    assert ambiguous.reason.render("es") == (
        "«03/04/2026» puede ser día/mes o mes/día. Leído como día/mes (2026-04-03); revíselo."
    )
    assert read_country("Atlantis", "Country of origin").reason.render("es") == (
        "«Atlantis» tras «Country of origin:» no es un país que conozcamos."
    )


def test_template_summary_renders_in_spanish_with_the_same_citations():
    from app.services import narrative

    place = Place("inv.pdf · page 1", document_id="d1")
    facts = CaseFacts(
        date(2026, 12, 1),
        claims=(
            ClaimFact("declared_origin", "DE", "document", "Seller A", place, "Germany"),
            ClaimFact("declared_origin", "CN", "document", "Seller B", place),
        ),
    )
    pack = narrative.build_pack(facts, [], analyzed=True)
    messages = narrative.template_messages(pack)
    english = narrative.draft_from_messages(messages, "en")
    spanish = narrative.draft_from_messages(messages, "es")
    assert english == narrative.template_draft(pack)
    assert [s.citations for s in spanish.statements] == [s.citations for s in english.statements]
    assert spanish.statements[1].text == (
        "Las fuentes no coinciden en el origen declarado: DE (1 fuente), CN (1 fuente)."
    )
    assert "no es una determinación legal" in spanish.caveat
    claim = next(i for i in pack if i.kind == "claim" and i.value == "DE")
    assert claim.text_msg.render("es") == (
        "Seller A (documento, inv.pdf · página 1) indica que el origen declarado es "
        "DE (impreso como «Germany»)."
    )
