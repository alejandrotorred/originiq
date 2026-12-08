"""keep the uploaded spreadsheet so a corrected copy can be built (D-044)

Revision ID: a7d3e5f20b18
Revises: 3e9a7c1b5d42
Create Date: 2026-12-07 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7d3e5f20b18"
down_revision: str | Sequence[str] | None = "3e9a7c1b5d42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable: imports made earlier have no stored file."""
    op.add_column("import_batch", sa.Column("original_file", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    op.drop_column("import_batch", "original_file")
