"""add password reset and auth version fields

Revision ID: e8f2a6c1d903
Revises: d4a9c8e21f70
Create Date: 2026-12-10
"""

from alembic import op
import sqlalchemy as sa


revision = "e8f2a6c1d903"
down_revision = "d4a9c8e21f70"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "password_reset_token_hash",
            sa.String(length=64),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "password_reset_expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "auth_version",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_users_password_reset_token_hash",
        "users",
        ["password_reset_token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_users_password_reset_token_hash",
        table_name="users",
    )
    op.drop_column("users", "auth_version")
    op.drop_column("users", "password_reset_expires_at")
    op.drop_column("users", "password_reset_token_hash")
