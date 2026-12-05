"""Supplier and product search after importing the demo files."""

import pytest

from tests.conftest import requires_db
from tests.test_imports_api import import_file

pytestmark = requires_db


@pytest.fixture
def loaded(client, workspace, demo_files):
    import_file(client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers")
    import_file(client, workspace, "products.xlsx", demo_files["products.xlsx"], "products")
    return workspace


def suppliers(client, ws, **params):
    res = client.get(f"/api/v1/workspaces/{ws.id}/suppliers", params=params)
    assert res.status_code == 200, res.text
    return res.json()


def test_supplier_list_and_filters(client, loaded):
    assert suppliers(client, loaded)["total"] == 10
    assert [s["supplier_code"] for s in suppliers(client, loaded, country="nl")["items"]] == [
        "S-009"
    ]
    traders = suppliers(client, loaded, role="trader")["items"]
    assert {s["supplier_code"] for s in traders} == {"S-002", "S-009"}
    page = suppliers(client, loaded, limit=3, offset=3)
    assert (len(page["items"]), page["total"]) == (3, 10)


@pytest.mark.parametrize(
    ("query", "code"),
    [
        ("QUORVANE gmbh", "S-001"),  # normalised name, legal suffix ignored
        ("Tessaline Trading Limited", "S-002"),  # alias
        ("de293847561", "S-001"),  # VAT, spaces and case ignored
        ("hornvik", "S-006"),  # accents ignored
        ("s-004", "S-004"),  # internal code
    ],
)
def test_supplier_search(client, loaded, query, code):
    assert [s["supplier_code"] for s in suppliers(client, loaded, q=query)["items"]] == [code]


def test_supplier_detail_has_aliases_identifiers_addresses_and_source(client, loaded):
    item = suppliers(client, loaded, q="S-002")["items"][0]
    res = client.get(f"/api/v1/workspaces/{loaded.id}/suppliers/{item['id']}")
    assert res.status_code == 200
    detail = res.json()
    assert {(i["scheme"], i["value"]) for i in detail["identifiers"]} == {
        ("internal", "S002"),
        ("VAT", "IE9876543W"),
        ("DUNS", "271828182"),
    }
    assert {(a["type"], a["country"]) for a in detail["addresses"]} == {
        ("registered", "IE"),
        ("ship_from", "NL"),
    }
    assert detail["aliases"] == [{"alias": "Tessaline Trading Limited"}]
    assert detail["source_record"]["locator"]["row"] == 3


def test_product_search_and_detail(client, loaded):
    url = f"/api/v1/workspaces/{loaded.id}/products"
    assert client.get(url).json()["total"] == 20
    found = client.get(url, params={"q": "qc-bl60-24"}).json()["items"]  # by MPN
    assert [p["sku"] for p in found] == ["PRD-1001"]
    found = client.get(url, params={"q": "100%"}).json()["items"]  # % is not a wildcard
    assert found == []

    detail = client.get(f"{url}/{found_id(client, url, 'PRD-2001')}").json()
    assert detail["hs_code_declared"] == "85044090"
    assert detail["suppliers"][0]["supplier_code"] == "S-002"
    assert detail["suppliers"][0]["relation"] == "sells"
    assert detail["source_record"]["locator"] == {
        "file": "products.xlsx",
        "sheet": "Products",
        "row": 7,
    }

    unknown = client.get(f"{url}/{found_id(client, url, 'PRD-9003')}").json()
    assert unknown["suppliers"] == []  # vendor S-099 did not exist


def found_id(client, url, sku):
    return client.get(url, params={"q": sku}).json()["items"][0]["id"]


def test_filter_products_by_supplier(client, loaded):
    item = suppliers(client, loaded, q="S-004")["items"][0]
    res = client.get(f"/api/v1/workspaces/{loaded.id}/products", params={"supplier_id": item["id"]})
    assert {p["sku"] for p in res.json()["items"]} == {"PRD-3001", "PRD-3002", "PRD-3003"}


def test_unknown_workspace_and_supplier_return_404(client, loaded):
    import uuid

    assert client.get(f"/api/v1/workspaces/{uuid.uuid4()}/suppliers").status_code == 404
    res = client.get(f"/api/v1/workspaces/{loaded.id}/suppliers/{uuid.uuid4()}")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "http_404"
