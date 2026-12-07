"""document checklist: required documents per supplier and product (D-043)

Revision ID: 3e9a7c1b5d42
Revises: 8c4f2d6e1a37
Create Date: 2026-12-07 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3e9a7c1b5d42"
down_revision: str | Sequence[str] | None = "8c4f2d6e1a37"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DOC_TYPES = (
    "invoice",
    "origin_declaration",
    "origin_certificate",
    "tech_sheet",
    "bom",
    "packing_list",
    "other",
)


def upgrade() -> None:
    op.create_table(
        "document_requirement",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column(
            "doc_type",
            sa.Enum(
                *DOC_TYPES,
                name="required_doc_type",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=320), nullable=False),
        sa.Column("last_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_requested_by", sa.String(length=320), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspace.id"],
            name=op.f("fk_document_requirement_workspace_id_workspace"),
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id"],
            ["supplier.id"],
            name=op.f("fk_document_requirement_supplier_id_supplier"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_document_requirement_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_requirement")),
        sa.UniqueConstraint(
            "workspace_id",
            "supplier_id",
            "product_id",
            "doc_type",
            name="uq_document_requirement_item",
            postgresql_nulls_not_distinct=True,
        ),
    )
    for column in ("workspace_id", "supplier_id", "product_id"):
        op.create_index(op.f(f"ix_document_requirement_{column}"), "document_requirement", [column])


def downgrade() -> None:
    for column in ("product_id", "supplier_id", "workspace_id"):
        op.drop_index(op.f(f"ix_document_requirement_{column}"), table_name="document_requirement")
    op.drop_table("document_requirement")
