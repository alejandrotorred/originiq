"""Search and detail queries for suppliers and products. Always scoped to one workspace."""

import uuid

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Product,
    ProductIdentifier,
    Supplier,
    SupplierAlias,
    SupplierIdentifier,
    SupplierProductRelationship,
)
from app.services.normalize import normalize_identifier, normalize_name


def escape_like(value: str) -> str:
    """Make % and _ in user input literal characters inside a LIKE pattern."""
    return value.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")


def _page(session: Session, stmt: Select, limit: int, offset: int) -> tuple[list, int]:
    total = session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    items = list(session.scalars(stmt.limit(limit).offset(offset)))
    return items, total or 0


def search_suppliers(
    session: Session,
    workspace_id: uuid.UUID,
    q: str | None = None,
    country: str | None = None,
    role: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Supplier], int]:
    stmt = select(Supplier).where(Supplier.workspace_id == workspace_id)
    if q:
        # Search the normalised name and aliases (so "QUORVANE gmbh" finds "Quorvane
        # Components GmbH") and any identifier (VAT, DUNS, internal code).
        name_like = f"%{normalize_name(q)}%"
        ident = normalize_identifier(q)
        alias_match = select(SupplierAlias.supplier_id).where(
            SupplierAlias.normalized_alias.like(name_like)
        )
        ident_match = select(SupplierIdentifier.supplier_id).where(
            SupplierIdentifier.value == ident
        )
        stmt = stmt.where(
            or_(
                Supplier.normalized_name.like(name_like),
                Supplier.id.in_(alias_match),
                Supplier.id.in_(ident_match),
            )
        )
    if country:
        stmt = stmt.where(Supplier.hq_country == country.upper())
    if role:
        stmt = stmt.where(Supplier.role == role)
    return _page(session, stmt.order_by(Supplier.legal_name), limit, offset)


def get_supplier(
    session: Session, workspace_id: uuid.UUID, supplier_id: uuid.UUID
) -> Supplier | None:
    return session.scalar(
        select(Supplier)
        .where(Supplier.workspace_id == workspace_id, Supplier.id == supplier_id)
        .options(
            selectinload(Supplier.aliases),
            selectinload(Supplier.identifiers),
            selectinload(Supplier.addresses),
            selectinload(Supplier.source_record),
        )
    )


def search_products(
    session: Session,
    workspace_id: uuid.UUID,
    q: str | None = None,
    supplier_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Product], int]:
    stmt = select(Product).where(Product.workspace_id == workspace_id)
    if q:
        ident_match = select(ProductIdentifier.product_id).where(
            ProductIdentifier.value == normalize_identifier(q)
        )
        name_like = f"%{escape_like(q.strip())}%"
        stmt = stmt.where(
            or_(Product.name.ilike(name_like, escape="\\"), Product.id.in_(ident_match))
        )
    if supplier_id:
        linked = select(SupplierProductRelationship.product_id).where(
            SupplierProductRelationship.supplier_id == supplier_id
        )
        stmt = stmt.where(Product.id.in_(linked))
    return _page(session, stmt.order_by(Product.sku), limit, offset)


def get_product(session: Session, workspace_id: uuid.UUID, product_id: uuid.UUID) -> Product | None:
    return session.scalar(
        select(Product)
        .where(Product.workspace_id == workspace_id, Product.id == product_id)
        .options(
            selectinload(Product.identifiers),
            selectinload(Product.supplier_links).selectinload(SupplierProductRelationship.supplier),
            selectinload(Product.source_record),
        )
    )
