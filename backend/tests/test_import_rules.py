from app.services.import_rules import mapping_problems, suggest_mapping, validate_rows

SUPPLIER_COLUMNS = ["Vendor ID", "Company", "Country", "Type"]
SUPPLIER_MAPPING = {
    "supplier_code": "Vendor ID",
    "legal_name": "Company",
    "hq_country": "Country",
    "role": "Type",
}


def row(n, **values):
    return {"row": n, "values": values}


def test_suggest_mapping_uses_synonyms_and_ignores_case_and_spacing():
    assert suggest_mapping("suppliers", SUPPLIER_COLUMNS) == SUPPLIER_MAPPING
    assert suggest_mapping("products", ["item code", "PRODUCT NAME", "hs_code"]) == {
        "sku": "item code",
        "name": "PRODUCT NAME",
        "hs_code_declared": "hs_code",
    }


def test_mapping_problems():
    assert mapping_problems("suppliers", SUPPLIER_MAPPING, SUPPLIER_COLUMNS) == []
    problems = mapping_problems(
        "suppliers", {"supplier_code": "Nope", "colour": "Company"}, SUPPLIER_COLUMNS
    )
    assert "Unknown field 'colour'." in problems
    assert "Column 'Nope' is not in the file." in problems
    assert "Required field 'Legal name' is not mapped." in problems
    dup = mapping_problems(
        "suppliers", {"supplier_code": "Company", "legal_name": "Company"}, SUPPLIER_COLUMNS
    )
    assert "The same column is mapped to more than one field." in dup


def test_supplier_rows_errors_warnings_and_clean_values():
    rows = [
        row(
            2, **{"Vendor ID": "s-1", "Company": "Acme GmbH", "Country": "Germany", "Type": "Maker"}
        ),
        row(3, **{"Vendor ID": "S-1", "Company": "Acme 2", "Country": "DE", "Type": None}),
        row(4, **{"Vendor ID": "S-2", "Company": None, "Country": "XX", "Type": "Alien"}),
        row(5, **{"Vendor ID": "S-3", "Company": "Old Co", "Country": "de", "Type": None}),
    ]
    saved = {"S-3": {"legal_name": "Older Co", "hq_country": "DE", "role": "trader"}}
    report = validate_rows("suppliers", "csv", rows, SUPPLIER_MAPPING, existing=saved)
    assert (report["valid_rows"], report["invalid_rows"]) == (2, 2)

    first = report["rows"][0]
    assert first["valid"]
    assert first["clean"]["supplier_code"] == "S-1"
    assert first["clean"]["normalized_name"] == "acme"
    assert first["clean"]["hq_country"] == "DE"
    assert first["clean"]["role"] == "manufacturer"

    codes = {(i["row"], i["code"]) for i in report["issues"]}
    assert (2, "country_converted") in codes
    assert (3, "duplicate") in codes  # same code, different case
    assert {(4, "missing"), (4, "invalid_country"), (4, "unknown_role")} <= codes
    # Re-import (D-044): a saved code is an update, never an error. The empty "Type"
    # cell does not erase the saved role.
    fifth = report["rows"][3]
    assert fifth["action"] == "update"
    assert fifth["changes"] == [
        {"field": "legal_name", "column": "Company", "before": "Older Co", "after": "Old Co"}
    ]
    assert first["action"] == "new"
    assert (5, "country_converted") not in codes  # "de" -> "DE" is just upper-casing

    issue = next(i for i in report["issues"] if i["code"] == "invalid_country")
    assert issue["sheet"] == "csv"
    assert issue["column"] == "Country"
    assert issue["value"] == "XX"


def test_product_rows():
    mapping = {
        "sku": "SKU",
        "name": "Name",
        "hs_code_declared": "HS",
        "gtin": "EAN",
        "supplier_code": "Vendor",
        "relation": "Rel",
    }
    rows = [
        row(2, SKU="p-1", Name="Motor", HS="8501.31", EAN="4006381333931", Vendor="S-1", Rel=None),
        row(3, SKU="P-2", Name="Gear", HS="TBD", EAN="4006381333932", Vendor="S-9", Rel="sells"),
        row(4, SKU="P-3", Name="Nut", HS=None, EAN=None, Vendor=None, Rel="supplies"),
    ]
    report = validate_rows("products", "Sheet1", rows, mapping, known_supplier_codes={"S-1"})
    first, second, third = report["rows"]
    assert first["valid"]
    assert first["clean"]["sku"] == "P-1"
    assert first["clean"]["hs_code_declared"] == "850131"
    assert first["clean"]["relation"] == "sells"  # default
    assert first["clean"]["identifiers"] == [{"scheme": "GTIN", "value": "4006381333931"}]

    assert not second["valid"]
    second_codes = {i["code"] for i in second["issues"]}
    assert second_codes == {"invalid_hs", "gtin_check_digit", "unknown_supplier"}
    assert second["clean"]["supplier_code"] is None  # unknown supplier is dropped

    assert not third["valid"]
    assert {i["code"] for i in third["issues"]} == {"invalid_relation"}
