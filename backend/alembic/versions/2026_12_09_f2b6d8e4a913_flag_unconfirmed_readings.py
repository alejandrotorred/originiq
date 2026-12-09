"""flag unconfirmed readings: a flag says when it rests on an unchecked reading (D-050)

Revision ID: f2b6d8e4a913
Revises: e5a7c3d91f20
Create Date: 2026-12-09 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f2b6d8e4a913"
down_revision: str | Sequence[str] | None = "e5a7c3d91f20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable: flags saved before this change are filled on the next analysis."""
    op.add_column(
        "risk_flag",
        sa.Column("unconfirmed_readings", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("risk_flag", "unconfirmed_readings")
