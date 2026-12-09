"""flag resolved reason: say why a flag was resolved (D-046)

Revision ID: c4e8a1f6b237
Revises: a7d3e5f20b18
Create Date: 2026-12-09 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4e8a1f6b237"
down_revision: str | Sequence[str] | None = "a7d3e5f20b18"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable: flags resolved before this change keep no reason (shown as unknown)."""
    op.add_column(
        "risk_flag",
        sa.Column(
            "resolved_reason",
            sa.Enum(
                "data_changed",
                "document_removed",
                "rule_disabled",
                "rule_changed",
                name="flag_resolved_reason",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("risk_flag", "resolved_reason")
