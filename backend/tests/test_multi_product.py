"""Declarations that list several products, end to end (D-052)."""

from tests.conftest import requires_db
from tests.pdf_factory import make_pdf
from tests.test_cases_api import analyze, base, claims_by_type, demo  # noqa: F401 (fixture)

pytestmark = requires_db


def open_flags(case: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for f in case["flags"]:
        if f["status"] == "open":
            out.setdefault(f["rule_id"], []).append(f)
    return out


def test_case1_declaration_lists_three_products_only_ours_counts(client, demo):  # noqa: F811
    result = analyze(client, demo, 1)
    case = result["case"]
    assert claims_by_type(case)["declared_origin"] == {"DE"}  # not CN, not CZ
    assert result["contradictions"] == 0
    assert open_flags(case) == {}  # no R002 / R011 from the fan's China origin
    assert [(s["raw_value"], s["value"], s["part_number"]) for s in case["set_aside"]] == [
        ("China", "CN", "QC-FN12-05"),
        ("Czechia", "CZ", "QC-HX220-48"),
    ]
    assert all(s["document_name"] == "case1_declaration.pdf" for s in case["set_aside"])
    # The other part numbers are not "no match": they are other products on the list.
    assert case["unmatched"] == []


DECLARATION = [
    "DECLARATION OF ORIGIN",
    "Declaration number: QC-LTD-2026-02",
    "Date of issue: 2026-11-02",
    "Supplier: Quorvane Components GmbH",
    "Part number: QC-BL60-24-B",
    "Country of origin: Germany",
    "Part number: QC-FN12-05",
    "Country of origin: China",
    "Part number: QC-HX220-48",
    "Country of origin: Narnia",
]


def test_our_product_under_the_suppliers_number_counts_once_a_person_confirms_it(
    client,
    demo,  # noqa: F811
):
    product_id = analyze(client, demo, 1)["case"]["product"]["id"]
    case = client.post(
        f"{base(demo)}/cases",
        json={"title": "Long-term", "product_id": product_id, "check_date": "2026-12-01"},
    ).json()
    document = client.post(
        f"{base(demo)}/documents", files={"file": ("ltd.pdf", make_pdf([DECLARATION]))}
    ).json()
    url = f"{base(demo)}/cases/{case['id']}"
    assert client.post(f"{url}/documents", json={"document_id": document["id"]}).status_code == 200

    # QC-BL60-24-B is only similar to our QC-BL60-24, so nobody knows yet which block is
    # ours: no origin from this document counts, and R005 asks about every part number.
    first = client.post(f"{url}/analyze").json()["case"]
    from_document = {c["claim_type"] for c in first["claims"] if c["source_kind"] == "document"}
    assert "declared_origin" not in from_document
    assert {s["raw_value"] for s in first["set_aside"]} == {"Germany", "China", "Narnia"}
    assert sorted(f["inputs"]["part_number"] for f in open_flags(first)["R005"]) == [
        "QC-BL60-24-B",
        "QC-FN12-05",
        "QC-HX220-48",
    ]
    # "Narnia" is unreadable but about another product: not a field to review, no R009.
    assert first["needs_review"] == [] and "R009" not in open_flags(first)

    near = next(m for m in first["matches"] if m["mention_text"] == "QC-BL60-24-B")
    res = client.post(
        f"{base(demo)}/match-candidates/{near['id']}/decision", json={"decision": "confirm"}
    )
    assert res.status_code == 200, res.text

    second = client.post(f"{url}/analyze").json()["case"]
    from_document = [c for c in second["claims"] if c["source_kind"] == "document"]
    assert [(c["claim_type"], c["value"]) for c in from_document] == [("declared_origin", "DE")]
    assert {s["raw_value"] for s in second["set_aside"]} == {"China", "Narnia"}
    # Only our part number is still asked about (confirmed, but not our code); the
    # other products' R005 flags are resolved.
    assert [f["inputs"]["part_number"] for f in open_flags(second)["R005"]] == ["QC-BL60-24-B"]
    assert "R002" not in open_flags(second)


def test_report_lists_the_lines_left_out_in_english_and_spanish(client, demo):  # noqa: F811
    cid = analyze(client, demo, 1)["case"]["id"]
    url = f"{base(demo)}/cases/{cid}/report"
    english = client.get(url).text
    assert "Lines about other products (not used)" in english
    assert "Declared origin &quot;China&quot; under part number QC-FN12-05" in english
    spanish = client.get(url, headers={"Accept-Language": "es"}).text
    assert "Líneas de otros productos (no se usan)" in spanish
    assert "bajo el número de pieza QC-HX220-48 en case1_declaration.pdf" in spanish
