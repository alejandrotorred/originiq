"""Load the synthetic demo: spreadsheets, PDFs and the three golden cases.

Safe to run again: steps that are already done are skipped. All data is fictional
(see data/demo/README.md).
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REPO_ROOT
from app.db.models import InvestigationCase, Product, Supplier, Workspace
from app.services import cases, documents, imports

DEMO_DIR = REPO_ROOT / "data" / "demo"
# Fixed so freshness checks (Stage 5) give the same answer every day.
DEMO_CHECK_DATE = date(2026, 12, 1)


@dataclass(frozen=True)
class GoldenCase:
    title: str
    supplier_code: str
    sku: str
    files: tuple[str, ...]


GOLDEN_CASES = (
    GoldenCase(
        "Case 1 — Brushless DC motor from Quorvane (clean)",
        "S-001",
        "PRD-1001",
        ("case1_invoice.pdf", "case1_declaration.pdf"),
    ),
    GoldenCase(
        "Case 2 — Linear guide rail via trader Tessaline",
        "S-002",
        "PRD-2002",
        ("case2_invoice.pdf", "case2_certificate.pdf", "case2_declaration.pdf"),
    ),
    GoldenCase(
        "Case 3 — 48 V power supply from Tecvoro (conflicting paperwork)",
        "S-004",
        "PRD-3001",
        ("case3_invoice.pdf", "case3_declaration.pdf", "case3_bom.pdf"),
    ),
)


def _import_spreadsheet(session: Session, workspace: Workspace, name: str, kind: str, actor):
    batch = imports.create_import(session, workspace.id, kind, name, (DEMO_DIR / name).read_bytes())
    imports.apply_mapping(session, batch, batch.mapping or {})
    imports.commit_import(session, batch, actor)


def load_demo(
    session: Session, workspace: Workspace, actor: str, upload_dir: Path
) -> dict[str, int]:
    """Fill `workspace` with the demo data. Returns how many items were added."""
    done = {"spreadsheets": 0, "documents": 0, "cases": 0}

    def exists(model, column, value) -> bool:
        query = select(model.id).where(model.workspace_id == workspace.id, column == value)
        return session.scalar(query) is not None

    if not exists(Supplier, Supplier.supplier_code, "S-001"):
        _import_spreadsheet(session, workspace, "suppliers.csv", "suppliers", actor)
        done["spreadsheets"] += 1
    if not exists(Product, Product.sku, "PRD-1001"):
        _import_spreadsheet(session, workspace, "products.xlsx", "products", actor)
        done["spreadsheets"] += 1

    for golden in GOLDEN_CASES:
        if exists(InvestigationCase, InvestigationCase.title, golden.title):
            continue
        supplier = session.scalar(
            select(Supplier).where(
                Supplier.workspace_id == workspace.id,
                Supplier.supplier_code == golden.supplier_code,
            )
        )
        product = session.scalar(
            select(Product).where(Product.workspace_id == workspace.id, Product.sku == golden.sku)
        )
        case = cases.create_case(
            session,
            workspace.id,
            golden.title,
            actor,
            supplier_id=supplier.id if supplier else None,
            product_id=product.id if product else None,
            check_date=DEMO_CHECK_DATE,
        )
        done["cases"] += 1
        for name in golden.files:
            data = (DEMO_DIR / "documents" / name).read_bytes()
            document, created = documents.upload_document(
                session, workspace.id, name, data, actor, upload_dir
            )
            done["documents"] += int(created)
            if document.case_id is None:
                cases.attach_document(session, case, document.id, actor)
    return done
