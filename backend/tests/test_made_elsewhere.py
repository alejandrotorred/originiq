"""R011 end to end (D-049): a PDF names a factory in one country and declares another."""

from tests.conftest import requires_db
from tests.pdf_factory import make_pdf
from tests.test_flags_api import base

pytestmark = requires_db

DECLARATION = [
    "DECLARATION OF ORIGIN",
    "Declaration number: DO-2026-311",
    "Date of issue: 2026-11-02",
    "Supplier: Halvorsen Drives AB",
    "Manufacturing site: Shenzhen, China",
    "Country of origin: Germany",
]


def open_flags(case: dict) -> dict[str, dict]:
    return {f["rule_id"]: f for f in case["flags"] if f["status"] == "open"}


def test_a_factory_in_another_country_raises_r011_until_explained(client, workspace, upload_dir):
    case = client.post(
        f"{base(workspace)}/cases", json={"title": "Made elsewhere", "check_date": "2026-12-01"}
    ).json()
    document = client.post(
        f"{base(workspace)}/documents", files={"file": ("decl.pdf", make_pdf([DECLARATION]))}
    ).json()
    url = f"{base(workspace)}/cases/{case['id']}"
    assert client.post(f"{url}/documents", json={"document_id": document["id"]}).status_code == 200

    analysed = client.post(f"{url}/analyze").json()["case"]
    flag = open_flags(analysed)["R011"]
    assert flag["severity"] == "medium"
    assert flag["title"] == "Made in CN, but the declared origin is DE"
    assert [e["note"] for e in flag["evidence"]] == [
        "Halvorsen Drives AB names a manufacturing site in CN (printed “Shenzhen, China”)",
        "Halvorsen Drives AB declares origin DE (printed “Germany”)",
    ]
    assert "R008" not in open_flags(analysed)  # a site is known, so R008 stays quiet

    spanish = client.get(url, headers={"Accept-Language": "es"}).json()
    assert open_flags(spanish)["R011"]["title"] == (
        "Fabricado en CN, pero el origen declarado es DE"
    )

    # A reviewer finds the site was misread: correcting it resolves the flag.
    site = next(e for e in document["extractions"] if e["field_name"] == "manufacturing_country")
    res = client.patch(
        f"{base(workspace)}/extractions/{site['id']}", json={"action": "correct", "value": "DE"}
    )
    assert res.status_code == 200, res.text
    again = client.post(f"{url}/analyze").json()
    assert "R011" not in open_flags(again["case"])
    resolved = next(f for f in again["case"]["flags"] if f["rule_id"] == "R011")
    assert (resolved["status"], resolved["resolved_reason"]) == ("resolved", "data_changed")
