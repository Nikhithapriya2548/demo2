"""Update user roles to admin, supervisor, operator."""

from typing import Sequence, Union

from alembic import op

revision: str = "002_update_user_roles"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'supervisor'")
    op.execute("UPDATE users SET role = 'supervisor' WHERE role = 'engineer'")
    op.execute("UPDATE users SET role = 'operator' WHERE role = 'viewer'")


def downgrade() -> None:
    op.execute("UPDATE users SET role = 'engineer' WHERE role = 'supervisor'")
    op.execute(
        "UPDATE users SET role = 'viewer' WHERE role = 'operator' AND email = 'viewer@cablesim.local'"
    )
