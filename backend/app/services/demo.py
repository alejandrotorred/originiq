"""Load the synthetic demo: spreadsheets, PDFs and the three golden cases.

Safe to run again: steps that are already done are skipped. All data is fictional
(see data/demo/README.md).
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import REPO_ROOT
from app.db.models import (
    AuditLog,
    Document,
    ImportBatch,
    InvestigationCase,
    Product,
    ReviewDecision,
    RuleDefinition,
    SourceRecord,
    Supplier,
    Workspace,
)
from app.services import cases, checklist, documents, imports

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

# The case the home page's "Open the demo case" button opens (Stage 8.5 step 4):
# Case 2 shows the most in one place (a trader, conflicting origins, dates).
SHOWCASE_CASE_TITLE = GOLDEN_CASES[1].title

# Demo checklist (Stage 9.1, D-043): (supplier code, SKU or None for all products,
# document type). Chosen so the list shows every state the demo data allows:
# OK (case 1 and 3 declarations), expired (case 2 declaration), no end date (case 2
# certificate) and missing (no documents at all for these suppliers or products).
DEMO_REQUIREMENTS = (
    ("S-001", "PRD-1001", "origin_declaration"),
    ("S-001", "PRD-1002", "origin_declaration"),
    ("S-002", "PRD-2002", "origin_declaration"),
    ("S-002", None, "origin_certificate"),
    ("S-004", "PRD-3001", "origin_declaration"),
    ("S-003", "PRD-2003", "origin_declaration"),
    ("S-006", "PRD-5001", "origin_certificate"),
)

# The answer key: the open flags each case must have after analysis (D-027). Case 3
# is after the scripted review step ("P.R. China" corrected to China).
EXPECTED_FLAGS = {
    1: frozenset(),
    2: frozenset({"R003", "R004", "R006", "R008", "R009"}),
    3: frozenset({"R002", "R005", "R007"}),
}
# Case 3 before that review step (what "Reset demo data" leaves on screen).
CASE3_BEFORE_REVIEW = frozenset({"R005", "R007", "R008", "R009"})


def _import_spreadsheet(session: Session, workspace: Workspace, name: str, kind: str, actor):
    batch = imports.create_import(session, workspace.id, kind, name, (DEMO_DIR / name).read_bytes())
    imports.apply_mapping(session, batch, batch.mapping or {})
    imports.commit_import(session, batch, actor)


def load_demo(
    session: Session, workspace: Workspace, actor: str, upload_dir: Path
) -> dict[str, int]:
    """Fill `workspace` with the demo data. Returns how many items were added."""
    done = {"spreadsheets": 0, "documents": 0, "cases": 0, "requirements": 0}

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
    done["requirements"] = _load_requirements(session, workspace, actor)
    return done


def _load_requirements(session: Session, workspace: Workspace, actor: str) -> int:
    added = 0
    for code, sku, doc_type in DEMO_REQUIREMENTS:
        supplier_id = session.scalar(
            select(Supplier.id).where(
                Supplier.workspace_id == workspace.id, Supplier.supplier_code == code
            )
        )
        product_id = (
            session.scalar(
                select(Product.id).where(Product.workspace_id == workspace.id, Product.sku == sku)
            )
            if sku
            else None
        )
        if supplier_id is None or (sku and product_id is None):
            continue
        try:
            checklist.add_requirement(
                session,
                workspace.id,
                actor,
                supplier_id=supplier_id,
                product_id=product_id,
                doc_type=doc_type,
            )
            added += 1
        except checklist.ChecklistProblem as problem:
            if problem.code != "requirement_exists":  # already loaded: skip
                raise
    return added


class DemoProblem(ValueError):
    """Reset was asked for a workspace that is not a demo workspace."""


def clear_workspace(session: Session, workspace: Workspace) -> None:
    """Delete the workspace's data, keeping the workspace, its users and its audit log.

    Order matters because of foreign keys. Deleting a case removes, through ON DELETE
    CASCADE, its events, match candidates, claims + evidence, flags + flag evidence
    and narratives. Review decisions are deleted just before (RESTRICT, D-055).
    Supplier/product children (aliases, identifiers, addresses, links) and document
    pages/extractions cascade the same way.
    Uploaded files stay on disk: they are stored by hash, so re-uploading the same
    PDF reuses the same file name.
    """
    ws = workspace.id
    session.execute(update(Document).where(Document.workspace_id == ws).values(case_id=None))
    # Decisions first: review_decision.case_id is ON DELETE RESTRICT (D-055).
    session.execute(delete(ReviewDecision).where(ReviewDecision.workspace_id == ws))
    session.execute(delete(InvestigationCase).where(InvestigationCase.workspace_id == ws))
    session.execute(delete(Supplier).where(Supplier.workspace_id == ws))
    session.execute(delete(Product).where(Product.workspace_id == ws))
    session.execute(delete(SourceRecord).where(SourceRecord.workspace_id == ws))
    session.execute(delete(Document).where(Document.workspace_id == ws))
    session.execute(delete(ImportBatch).where(ImportBatch.workspace_id == ws))
    session.execute(delete(RuleDefinition).where(RuleDefinition.workspace_id == ws))


def reset_demo(
    session: Session, workspace: Workspace, actor: str, upload_dir: Path
) -> dict[str, int]:
    """Flow D: wipe the demo workspace, reload the demo data and analyse the 3 cases.

    Refuses any workspace not marked is_demo, so real work can never be wiped by it.
    The audit log is kept (it is append-only, D-030) and gets one "demo.reset" entry.
    The Case 3 review ("P.R. China" -> China) is NOT done here: it is a step of the
    demo script, so the presenter can show a correction changing the flags.
    """
    if not workspace.is_demo:
        raise DemoProblem("Only a demo workspace can be reset.")
    clear_workspace(session, workspace)
    session.commit()
    added = load_demo(session, workspace, actor, upload_dir)
    open_flags = 0
    for case in cases.list_cases(session, workspace.id):
        open_flags += cases.analyze(session, case, actor)["flags"]["open"]
    result = {**added, "open_flags": open_flags}
    session.add(
        AuditLog(
            workspace_id=workspace.id,
            actor=actor,
            action="demo.reset",
            entity_type="workspace",
            entity_id=workspace.id,
            after=result,
        )
    )
    session.commit()
    return result
