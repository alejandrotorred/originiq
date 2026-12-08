"""Excel round trip (D-044): re-import with a change preview, and the corrected copy."""

import io
import zipfile
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from app.db.models import AuditLog, ImportBatch, Product, SourceRecord, Supplier
from app.services.excel_roundtrip import (
    MAX_CELLS,
    CorrectionProblem,
    Mark,
    build_corrected_copy,
    check_size,
    count_cells,
    plan_marks,
)
from app.services.import_rules import validate_rows
from tests.conftest import requires_db


def ws_url(ws):
    return f"/api/v1/workspaces/{ws.id}"


def upload_and_check(client, ws, name, data, kind, lang="en"):
    headers = {"Accept-Language": lang}
    res = client.post(
        f"{ws_url(ws)}/imports", files={"file": (name, data)}, data={"kind": kind}, headers=headers
    )
    assert res.status_code == 201, res.text
    body = res.json()
    url = f"{ws_url(ws)}/imports/{body['id']}"
    res = client.post(f"{url}/mapping", json={"mapping": body["mapping"]}, headers=headers)
    assert res.status_code == 200, res.text
    return url, res.json()


def commit(client, url):
    res = client.post(f"{url}/commit")
    assert res.status_code == 200, res.text
    return res.json()


def edited_suppliers_csv(original: bytes) -> bytes:
    """The demo file after a person fixed it in Excel: S-002 moved its HQ to the UK and
    lost its city cell, S-010 is gone, S-020 is new, and row 15's bad country is fixed."""
    lines = original.decode("utf-8-sig").splitlines()
    out = []
    for line in lines:
        if line.startswith("S-002,"):
            line = line.replace(",Ireland,", ",United Kingdom,").replace(",Cork,", ",,")
        if line.startswith("S-010,"):
            continue
        out.append(line.replace(",XX,", ",PT,"))
    out.append("S-020,Nuevo Proveedor SL,Spain,Manufacturer,,,,Calle Mayor 1,Madrid,ES")
    return ("\n".join(out) + "\n").encode("utf-8")


# ---------------------------------------------------------------- pure checks


def test_empty_cell_never_erases_and_unknown_role_is_not_a_change():
    mapping = {"supplier_code": "Code", "legal_name": "Name", "hq_country": "HQ", "role": "Role"}
    saved = {"S-1": {"legal_name": "Acme", "hq_country": "DE", "role": "trader"}}
    rows = [{"row": 2, "values": {"Code": "S-1", "Name": "Acme", "Role": "Agent"}}]
    report = validate_rows("suppliers", "csv", rows, mapping, existing=saved)
    assert report["rows"][0]["action"] == "same"  # empty HQ and unknown "Agent" keep saved
    assert report["not_in_file"] == []
    report = validate_rows("suppliers", "csv", [], mapping, existing=saved)
    assert report["not_in_file"] == ["S-1"]


def test_plan_marks_writes_standard_forms_only_and_explains_errors():
    mapping = {"supplier_code": "Code", "legal_name": "Name", "hq_country": "HQ", "role": "Role"}
    rows = [
        {"row": 2, "values": {"Code": "s-1", "Name": "Acme", "HQ": "Spain", "Role": "Maker"}},
        {"row": 3, "values": {"Code": "S-2", "Name": "Beta", "HQ": "de"}},
        {"row": 4, "values": {"Code": "S-3", "HQ": "Atlantis"}},
    ]
    report = validate_rows("suppliers", "csv", rows, mapping)
    marks = plan_marks("suppliers", mapping, rows, report, "es")
    by_cell = {(m.row, m.column): m for m in marks}
    assert by_cell[(2, "Code")].after == "S-1"
    assert by_cell[(2, "HQ")].kind == "written" and by_cell[(2, "HQ")].after == "ES"
    assert "código de país" in by_cell[(2, "HQ")].note
    assert (2, "Role") not in by_cell  # role words stay the person's own
    assert (3, "HQ") not in by_cell  # "de" -> "DE" is only capitals
    assert by_cell[(4, "HQ")].kind == "error"
    assert "no es un país conocido" in by_cell[(4, "HQ")].note
    assert by_cell[(4, "Name")].kind == "error"  # missing legal name: the empty cell


def test_formula_cells_are_never_overwritten():
    wb = Workbook()
    sheet = wb.active
    sheet.append(["Code", "Name", "HQ"])
    sheet.append(["S-1", "Acme", '=UPPER("spain")'])
    buf = io.BytesIO()
    wb.save(buf)
    mark = Mark(2, "HQ", "written", "Spain", "ES", "OriginIQ: written")
    data, name = build_corrected_copy(
        file_name="mine.xlsx",
        data=buf.getvalue(),
        sheet_name="Sheet",
        columns=["Code", "Name", "HQ"],
        marks=[mark],
        locale="en",
        today=date(2026, 12, 7),
    )
    assert name == "mine_corrected.xlsx"
    out = load_workbook(io.BytesIO(data))
    assert out["Sheet"]["C2"].value == '=UPPER("spain")'
    assert "holds a formula" in out["Sheet"]["C2"].comment.text
    assert out["OriginIQ"]["D4"].value == "Formula: not changed"


def test_size_limit():
    check_size(1000, 200)
    with pytest.raises(CorrectionProblem):
        check_size(MAX_CELLS // 10 + 1, 10)


def test_cells_on_other_sheets_count_before_the_workbook_is_loaded(monkeypatch):
    """A small first sheet must not hide a huge second sheet (memory on a small host)."""
    wb = Workbook()
    wb.active.append(["Code", "Name"])
    wb.active.append(["S-1", "Acme"])
    hidden = wb.create_sheet("Big")
    for r in range(1, 301):
        hidden.append([f"v{r}-{c}" for c in range(10)])  # 3,000 cells
    buf = io.BytesIO()
    wb.save(buf)
    data = buf.getvalue()
    assert count_cells(data) == 4 + 3000

    import app.services.excel_roundtrip as roundtrip

    monkeypatch.setattr(roundtrip, "MAX_CELLS", 1000)
    loaded = []
    monkeypatch.setattr(roundtrip, "load_workbook", lambda *a, **k: loaded.append(1))
    with pytest.raises(CorrectionProblem) as err:
        build_corrected_copy(
            file_name="mine.xlsx",
            data=data,
            sheet_name="Sheet",
            columns=["Code", "Name"],
            marks=[],
            locale="en",
        )
    assert err.value.code == "too_big_to_correct"
    assert loaded == []  # refused before openpyxl built anything


def test_cell_count_finds_sheets_under_any_name_and_any_prefix():
    """A sheet moved out of xl/worksheets/, or cells written with an unusual namespace
    prefix, still count."""
    rows = "".join(f'<row r="{r}"><a.b-c:c r="A{r}"/><c r="B{r}"/></row>' for r in range(1, 51))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(
            "custom/data/part1.bin", f"<worksheet><sheetData>{rows}</sheetData></worksheet>"
        )
    assert count_cells(buf.getvalue()) == 100


# ---------------------------------------------------------------- through the API


@requires_db
def test_reimport_shows_changes_then_updates_with_audit_and_provenance(
    client, workspace, demo_files, db_session
):
    url, _ = upload_and_check(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    )
    commit(client, url)

    edited = edited_suppliers_csv(demo_files["suppliers.csv"])
    url, body = upload_and_check(client, workspace, "suppliers_v2.csv", edited, "suppliers")
    v = body["validation"]
    assert (v["new_rows"], v["updated_rows"]) == (2, 1)  # S-020 and the fixed row 15
    assert v["not_in_file"] == ["S-010"]
    changes = {(c["code"], c["field"]): c for c in v["changes"]}
    assert changes[("S-002", "hq_country")]["before"] == "IE"
    assert changes[("S-002", "hq_country")]["after"] == "GB"
    assert ("S-002", "city") not in changes  # the emptied cell keeps "Cork"

    result = commit(client, url)
    assert (result["created"], result["updated"], result["unchanged"]) == (2, 1, 8)

    trader = db_session.scalar(
        select(Supplier).where(
            Supplier.workspace_id == workspace.id, Supplier.supplier_code == "S-002"
        )
    )
    db_session.refresh(trader)
    assert trader.hq_country == "GB"
    registered = next(a for a in trader.addresses if a.type == "registered")
    assert (registered.country, registered.city) == ("GB", "Cork")
    source = db_session.get(SourceRecord, trader.source_record_id)
    assert source.locator["file"] == "suppliers_v2.csv"
    gone = db_session.scalar(
        select(Supplier).where(
            Supplier.workspace_id == workspace.id, Supplier.supplier_code == "S-010"
        )
    )
    assert gone is not None  # missing from the file is never a delete

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.workspace_id == workspace.id,
            AuditLog.action == "supplier.update_from_import",
        )
    )
    assert audit.before == {"code": "S-002", "hq_country": "IE"}
    assert audit.after["hq_country"] == "GB" and audit.after["row"] == 3


@requires_db
def test_product_reimport_changes_recorded_origin_and_supplier(
    client, workspace, demo_files, db_session
):
    for name, kind in (("suppliers.csv", "suppliers"), ("products.xlsx", "products")):
        url, _ = upload_and_check(client, workspace, name, demo_files[name], kind)
        commit(client, url)

    wb = load_workbook(io.BytesIO(demo_files["products.xlsx"]))
    sheet = wb["Products"]
    headers = [c.value for c in sheet[3]]
    origin_col = headers.index("Country of origin") + 1
    vendor_col = next(i for i, h in enumerate(headers, 1) if h and "vendor" in h.lower())
    sheet.cell(row=8, column=origin_col).value = "Viet Nam"  # PRD-2002: IE -> VN
    sheet.cell(row=8, column=vendor_col).value = "S-003"
    buf = io.BytesIO()
    wb.save(buf)

    url, body = upload_and_check(client, workspace, "products.xlsx", buf.getvalue(), "products")
    fields = {(c["code"], c["field"]) for c in body["validation"]["changes"]}
    assert fields == {("PRD-2002", "origin_country_recorded"), ("PRD-2002", "supplier_code")}
    assert commit(client, url)["updated"] == 1

    product = db_session.scalar(
        select(Product).where(Product.workspace_id == workspace.id, Product.sku == "PRD-2002")
    )
    db_session.refresh(product)
    assert product.origin_country_recorded == "VN"
    assert [link.supplier.supplier_code for link in product.supplier_links] == ["S-003"]


@requires_db
def test_corrected_copy_of_a_csv_in_spanish(client, workspace, demo_files):
    url, body = upload_and_check(
        client, workspace, "proveedores.csv", demo_files["suppliers.csv"], "suppliers", "es"
    )
    assert body["can_download_corrected"]
    issue = next(i for i in body["validation"]["issues"] if i["code"] == "invalid_country")
    assert issue["message"] == "'XX' no es un país conocido."

    res = client.get(f"{url}/corrected", headers={"Accept-Language": "es"})
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert 'filename="proveedores_corregido.xlsx"' in res.headers["content-disposition"]

    wb = load_workbook(io.BytesIO(res.content))
    assert wb.sheetnames == ["csv", "OriginIQ"]
    data = wb["csv"]
    assert data["C3"].value == "IE"  # was "Ireland" (S-002, row 3)
    assert "Ireland" in data["C3"].comment.text and "código de país" in data["C3"].comment.text
    assert data["J3"].value == "NL"  # ships from "Netherlands"
    assert data["C15"].value == "XX"  # errors are never changed, only marked
    assert data["C15"].fill.start_color.rgb.endswith("F8CBCB")
    assert "fila no guardada" in data["C15"].comment.text
    summary = wb["OriginIQ"]
    assert "Su archivo original no se modificó" in summary["A1"].value
    assert summary["A3"].value == "Hoja"


@requires_db
def test_corrected_copy_keeps_the_workbook_and_adds_a_sheet(client, workspace, demo_files):
    url, _ = upload_and_check(
        client, workspace, "suppliers.csv", demo_files["suppliers.csv"], "suppliers"
    )
    commit(client, url)
    url, _ = upload_and_check(
        client, workspace, "products.xlsx", demo_files["products.xlsx"], "products"
    )
    res = client.get(f"{url}/corrected")
    assert res.status_code == 200, res.text
    wb = load_workbook(io.BytesIO(res.content))
    assert wb.sheetnames == ["Products", "Notes", "OriginIQ"]  # nothing lost, one added
    original = load_workbook(io.BytesIO(demo_files["products.xlsx"]))
    assert wb["Products"]["A1"].value == original["Products"]["A1"].value  # title line kept
    marked_rows = {int(c.value) for c in wb["OriginIQ"]["B"][3:] if c.value}
    assert {5, 22, 23, 24, 25, 26} <= marked_rows


@requires_db
def test_text_that_looks_like_a_formula_stays_text(client, workspace):
    csv = b'Supplier Code,Legal Name,HQ Country\nS-1,=HYPERLINK("x"),Spain\n'
    url, _ = upload_and_check(client, workspace, "a.csv", csv, "suppliers")
    res = client.get(f"{url}/corrected")
    assert res.status_code == 200
    cell = load_workbook(io.BytesIO(res.content))["csv"]["B2"]
    assert cell.data_type == "s" and cell.value.startswith("=HYPERLINK")


@requires_db
def test_corrected_copy_needs_a_check_and_a_stored_file(client, workspace, db_session):
    csv = b"Supplier Code,Legal Name\nS-1,Acme\n"
    res = client.post(
        f"{ws_url(workspace)}/imports", files={"file": ("a.csv", csv)}, data={"kind": "suppliers"}
    )
    batch_url = f"{ws_url(workspace)}/imports/{res.json()['id']}"
    res = client.get(f"{batch_url}/corrected")
    assert res.status_code == 400 and res.json()["error"]["code"] == "not_checked_yet"

    url, body = upload_and_check(client, workspace, "a.csv", csv, "suppliers")
    batch = db_session.get(ImportBatch, body["id"])
    batch.original_file = None  # an import made before D-044
    db_session.commit()
    res = client.get(f"{url}/corrected", headers={"Accept-Language": "es"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "no_original_file"
    assert "Vuelva a subirlo" in res.json()["error"]["message"]


@requires_db
def test_non_ascii_file_name_in_download_header(client, workspace):
    csv = b"Supplier Code,Legal Name\nS-1,Acme\n"
    url, _ = upload_and_check(client, workspace, "proveedores año.csv", csv, "suppliers", "es")
    res = client.get(f"{url}/corrected", headers={"Accept-Language": "es"})
    disposition = res.headers["content-disposition"]
    assert 'filename="proveedores_a_o_corregido.xlsx"' in disposition
    assert "filename*=UTF-8''proveedores%20a%C3%B1o_corregido.xlsx" in disposition
