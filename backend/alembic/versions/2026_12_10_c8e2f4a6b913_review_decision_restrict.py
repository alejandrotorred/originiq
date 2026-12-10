"""review_decision.case_id ON DELETE RESTRICT: a case with decisions cannot be deleted (D-055)

The app checks for decisions before deleting a case, but a decision written between
that check and the delete would have been removed by the old ON DELETE CASCADE.
With RESTRICT the database refuses the delete instead.

Revision ID: c8e2f4a6b913
Revises: b3d7e9a1c524
Create Date: 2026-12-10 16:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c8e2f4a6b913"
down_revision: str | Sequence[str] | None = "b3d7e9a1c524"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK = "fk_review_decision_case_id_investigation_case"


def _recreate(ondelete: str) -> None:
    # Raw SQL: op.drop_constraint would add the naming-convention prefix a second time.
    op.execute(f"ALTER TABLE review_decision DROP CONSTRAINT {FK}")
    op.execute(
        f"ALTER TABLE review_decision ADD CONSTRAINT {FK} FOREIGN KEY (case_id) "
        f"REFERENCES investigation_case (id) ON DELETE {ondelete}"
    )


def upgrade() -> None:
    _recreate("RESTRICT")


def downgrade() -> None:
    _recreate("CASCADE")
