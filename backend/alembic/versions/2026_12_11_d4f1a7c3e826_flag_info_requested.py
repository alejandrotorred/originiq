"""risk_flag.info_requested_at / _by: when the supplier was asked about a flag (D-057)

Set by "Mark as asked" on the chase list when the email included a line for an
open "needs more information" flag.

Revision ID: d4f1a7c3e826
Revises: c8e2f4a6b913
Create Date: 2026-12-11 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4f1a7c3e826"
down_revision: str | Sequence[str] | None = "c8e2f4a6b913"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "risk_flag", sa.Column("info_requested_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("risk_flag", sa.Column("info_requested_by", sa.String(length=320), nullable=True))


def downgrade() -> None:
    op.drop_column("risk_flag", "info_requested_by")
    op.drop_column("risk_flag", "info_requested_at")
