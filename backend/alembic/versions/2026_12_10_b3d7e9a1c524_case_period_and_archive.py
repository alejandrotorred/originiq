"""case period and archive: optional period dates (D-054), archived_at/by (D-055)

Revision ID: b3d7e9a1c524
Revises: f2b6d8e4a913
Create Date: 2026-12-10 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b3d7e9a1c524"
down_revision: str | Sequence[str] | None = "f2b6d8e4a913"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("investigation_case", sa.Column("period_start", sa.Date(), nullable=True))
    op.add_column("investigation_case", sa.Column("period_end", sa.Date(), nullable=True))
    op.add_column(
        "investigation_case",
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "investigation_case", sa.Column("archived_by", sa.String(length=320), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("investigation_case", "archived_by")
    op.drop_column("investigation_case", "archived_at")
    op.drop_column("investigation_case", "period_end")
    op.drop_column("investigation_case", "period_start")
