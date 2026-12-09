"""claim origin kind: preferential / non-preferential / not stated (D-048)

Revision ID: e5a7c3d91f20
Revises: d9b2f47a0c15
Create Date: 2026-12-09 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e5a7c3d91f20"
down_revision: str | Sequence[str] | None = "d9b2f47a0c15"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nullable: only declared-origin claims have a kind. Claims are rebuilt on the next
    analysis (D-022), so existing rows simply get their kind then."""
    op.add_column(
        "origin_claim",
        sa.Column(
            "origin_kind",
            sa.Enum(
                "non_preferential",
                "preferential",
                "not_stated",
                name="origin_kind",
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=True,
        ),
    )
    op.add_column("origin_claim", sa.Column("preference_agreement", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("origin_claim", "preference_agreement")
    op.drop_column("origin_claim", "origin_kind")
