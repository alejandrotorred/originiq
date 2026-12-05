import pytest

from app.services.normalize import (
    clean_text,
    gtin_check_digit_ok,
    normalize_country,
    normalize_hs_code,
    normalize_identifier,
    normalize_name,
    split_list,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Quorvane Components GmbH", "quorvane components"),
        ("QUORVANE COMPONENTS g.m.b.h.", "quorvane components"),
        ("  Quorvane   Components, GmbH ", "quorvane components"),
        ("Velmora Precision Co., Ltd.", "velmora precision"),
        ("Tessaline Trading Limited", "tessaline trading"),
        ("Hörnvik Metall AB", "hornvik metall"),
        ("Brask & Ode S.A.", "brask and ode"),
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


def test_normalize_name_keeps_words_that_only_look_like_suffixes_inside():
    # "Cosa" contains "co" and "sa" but is not a legal suffix.
    assert normalize_name("Cosa Lighting SA") == "cosa lighting"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ie 1234567 t", "IE1234567T"),
        ("DE-123.456.789", "DE123456789"),
        ("15/048/3782", "150483782"),
    ],
)
def test_normalize_identifier(raw, expected):
    assert normalize_identifier(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("de", "DE"),
        ("Germany", "DE"),
        ("Viet Nam", "VN"),
        ("  the Netherlands ", "NL"),
        ("España", "ES"),
        ("People's Republic of China", "CN"),
        ("XX", None),
        ("Atlantis", None),
        ("", None),
    ],
)
def test_normalize_country(raw, expected):
    assert normalize_country(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("8471.30", "847130"), ("8504 40 90", "85044090"), ("85-44-42-90-99", "8544429099")],
)
def test_normalize_hs_code_valid(raw, expected):
    assert normalize_hs_code(raw) == expected


@pytest.mark.parametrize("raw", ["ABC", "8471", "12345678901", "84.71.3x"])
def test_normalize_hs_code_invalid(raw):
    assert normalize_hs_code(raw) is None


@pytest.mark.parametrize("gtin", ["4006381333931", "96385074", "036000291452"])
def test_gtin_valid(gtin):
    assert gtin_check_digit_ok(gtin)


@pytest.mark.parametrize("gtin", ["4006381333932", "123", "40063813339A1"])
def test_gtin_invalid(gtin):
    assert not gtin_check_digit_ok(gtin)


def test_clean_text_and_split_list():
    assert clean_text("  a \n b  ") == "a b"
    assert clean_text("   ") is None
    assert clean_text(None) is None
    assert split_list("A; B ;;C") == ["A", "B", "C"]
    assert split_list(None) == []
