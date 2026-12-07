"""extraction notes and template summaries as messages (D-041 part 2)

Revision ID: 8c4f2d6e1a37
Revises: 5b1e0c7a9d21
Create Date: 2026-12-07 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8c4f2d6e1a37"
down_revision: str | Sequence[str] | None = "5b1e0c7a9d21"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable: rows saved earlier keep their English text."""
    op.add_column(
        "document_extraction",
        sa.Column("confidence_reason_msg", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "narrative",
        sa.Column("content_msg", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("narrative", "content_msg")
    op.drop_column("document_extraction", "confidence_reason_msg")
