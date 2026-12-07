"""flag messages: store flag texts as message key + values (D-041)

Revision ID: 5b1e0c7a9d21
Revises: 16d24d3a673c
Create Date: 2026-12-07 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5b1e0c7a9d21"
down_revision: str | Sequence[str] | None = "16d24d3a673c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable columns: old flags keep their English text until the case is re-analysed."""
    op.add_column(
        "risk_flag",
        sa.Column("title_msg", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "risk_flag",
        sa.Column("explanation_msg", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "flag_evidence",
        sa.Column("note_msg", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("flag_evidence", "note_msg")
    op.drop_column("risk_flag", "explanation_msg")
    op.drop_column("risk_flag", "title_msg")
