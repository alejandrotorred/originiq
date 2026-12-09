"""Small, pure helpers that turn messy spreadsheet values into comparable values.

Rule of thumb: we always keep the original value too. A normalised value is only
used for search and matching, never shown as if it were what the source said.
"""

import re
import unicodedata

# ISO 3166-1 alpha-2 codes (officially assigned).
ISO_ALPHA2 = frozenset(
    """
    AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ
    BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM
    DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS
    GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN
    KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ
    MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM
    PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV
    SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI
    VN VU WF WS YE YT ZA ZM ZW
    """.split()
)

# Common English (and a few local) country names seen in supplier exports.
# Kept short on purpose; anything else must be given as an ISO code.
COUNTRY_NAMES = {
    "austria": "AT",
    "belgium": "BE",
    "brazil": "BR",
    "canada": "CA",
    "china": "CN",
    "peoples republic of china": "CN",
    "prc": "CN",
    "czech republic": "CZ",
    "czechia": "CZ",
    "denmark": "DK",
    "finland": "FI",
    "france": "FR",
    "germany": "DE",
    "deutschland": "DE",
    "greece": "GR",
    "hong kong": "HK",
    "hungary": "HU",
    "india": "IN",
    "indonesia": "ID",
    "ireland": "IE",
    "italy": "IT",
    "japan": "JP",
    "malaysia": "MY",
    "mexico": "MX",
    "morocco": "MA",
    "netherlands": "NL",
    "the netherlands": "NL",
    "holland": "NL",
    "norway": "NO",
    "poland": "PL",
    "portugal": "PT",
    "romania": "RO",
    "singapore": "SG",
    "south korea": "KR",
    "korea": "KR",
    "republic of korea": "KR",
    "spain": "ES",
    "espana": "ES",
    "sweden": "SE",
    "switzerland": "CH",
    "taiwan": "TW",
    "thailand": "TH",
    "turkey": "TR",
    "turkiye": "TR",
    "united kingdom": "GB",
    "uk": "GB",
    "great britain": "GB",
    "united states": "US",
    "united states of america": "US",
    "usa": "US",
    "vietnam": "VN",
    "viet nam": "VN",
}

# Legal-form words removed when comparing company names ("Acme GmbH" == "ACME").
LEGAL_SUFFIXES = frozenset(
    """
    ab ag as bv co company corp corporation gmbh inc incorporated jsc kft kg limited llc llp
    ltd nv oy plc pte pvt sa sarl sas sl spa srl
    """.split()
)


def strip_accents(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def clean_text(value: object) -> str | None:
    """Trim spaces and collapse inner whitespace. Empty becomes None."""
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def normalize_name(value: str) -> str:
    """Company name -> comparison key.

    "Quorvane Components GmbH" and "QUORVANE COMPONENTS g.m.b.h." both become
    "quorvane components". Steps: remove accents, lower case, join dotted
    abbreviations (g.m.b.h. -> gmbh), replace punctuation with spaces, drop
    legal-form words, collapse spaces.
    """
    text = strip_accents(value).lower().replace("&", " and ")
    text = re.sub(r"\b(?:[a-z]\.){2,}", lambda m: m.group(0).replace(".", ""), text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    words = [w for w in text.split() if w not in LEGAL_SUFFIXES]
    return " ".join(words)


def normalize_identifier(value: str) -> str:
    """Identifier -> upper case with spaces, dots, dashes and slashes removed."""
    return re.sub(r"[\s.\-/]+", "", value).upper()


def normalize_country(value: str) -> str | None:
    """ISO code or known country name -> ISO alpha-2 code; None if unknown."""
    text = strip_accents(value).strip()
    if len(text) == 2 and text.upper() in ISO_ALPHA2:
        return text.upper()
    key = re.sub(r"[^a-z ]+", "", text.lower().replace("'", "")).strip()
    key = re.sub(r"\s+", " ", key)
    return COUNTRY_NAMES.get(key)


# "EU" is not a country: in the EU it is only used for preferential origin (D-048).
EU_NAMES = frozenset({"eu", "european union", "union europea", "ue"})
EU = "EU"


def is_eu(value: str) -> bool:
    """ "EU", "European Union", "Unión Europea" -> True."""
    key = re.sub(r"[^a-z ]+", "", strip_accents(value).lower()).strip()
    return re.sub(r"\s+", " ", key) in EU_NAMES


# Kind of origin a statement is about (D-048). Words in English and Spanish.
ORIGIN_KIND_WORDS = {
    "preferential": "preferential",
    "preferential origin": "preferential",
    "preferencial": "preferential",
    "origen preferencial": "preferential",
    "non preferential": "non_preferential",
    "nonpreferential": "non_preferential",
    "not preferential": "non_preferential",
    "non preferential origin": "non_preferential",
    "no preferencial": "non_preferential",
    "origen no preferencial": "non_preferential",
}


def normalize_origin_kind(value: str) -> str | None:
    """ "Non-preferential" -> "non_preferential"; "Preferencial" -> "preferential"."""
    key = re.sub(r"[^a-z]+", " ", strip_accents(value).lower()).strip()
    return ORIGIN_KIND_WORDS.get(key)


def agreement_key(value: str | None) -> str:
    """Agreement name -> comparison key ("EU-Japan EPA" == "eu japan epa"); "" if none."""
    return re.sub(r"[^a-z0-9]+", " ", strip_accents(value or "").lower()).strip()


def normalize_hs_code(value: str) -> str | None:
    """Declared HS/tariff code -> digits only (6 to 10 digits); None if not valid."""
    digits = re.sub(r"[\s.\-]+", "", value)
    if not digits.isdigit() or not 6 <= len(digits) <= 10:
        return None
    return digits


def gtin_check_digit_ok(value: str) -> bool:
    """GTIN-8/12/13/14 check-digit test (GS1 mod-10 algorithm)."""
    if not value.isdigit() or len(value) not in (8, 12, 13, 14):
        return False
    *body, check = (int(d) for d in value)
    # From the right, weights alternate 3, 1, 3, 1 ... starting next to the check digit.
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def split_list(value: str | None, sep: str = ";") -> list[str]:
    """ "A; B ;;C" -> ["A", "B", "C"]"""
    if not value:
        return []
    return [part for part in (clean_text(p) for p in value.split(sep)) if part]
