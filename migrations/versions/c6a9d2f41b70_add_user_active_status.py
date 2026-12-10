"""add user active status

Revision ID: c6a9d2f41b70
Revises: 7d51c6e2a840
"""

from alembic import op
import sqlalchemy as sa


revision = "c6a9d2f41b70"
down_revision = "7d51c6e2a840"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "is_active")
