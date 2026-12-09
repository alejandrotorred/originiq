"""case conclusion: review decisions can target a whole case (D-047)

Revision ID: d9b2f47a0c15
Revises: c4e8a1f6b237
Create Date: 2026-12-09 15:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d9b2f47a0c15"
down_revision: str | Sequence[str] | None = "c4e8a1f6b237"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "'flag', 'claim', 'extraction', 'match'"
NEW = OLD + ", 'case'"


def upgrade() -> None:
    """Widen the CHECK list of review_decision.target_type (a CHECK, not a native enum)."""
    # Raw SQL: op.drop_constraint would add the naming-convention prefix a second time.
    op.execute("ALTER TABLE review_decision DROP CONSTRAINT ck_review_decision_review_target")
    op.execute(
        "ALTER TABLE review_decision ADD CONSTRAINT ck_review_decision_review_target "
        f"CHECK (target_type IN ({NEW}))"
    )


def downgrade() -> None:
    op.execute("DELETE FROM review_decision WHERE target_type = 'case'")
    # Raw SQL: op.drop_constraint would add the naming-convention prefix a second time.
    op.execute("ALTER TABLE review_decision DROP CONSTRAINT ck_review_decision_review_target")
    op.execute(
        "ALTER TABLE review_decision ADD CONSTRAINT ck_review_decision_review_target "
        f"CHECK (target_type IN ({OLD}))"
    )
