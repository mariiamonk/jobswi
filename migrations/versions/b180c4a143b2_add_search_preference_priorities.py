"""add search preference priorities

Revision ID: b180c4a143b2
Revises: 1a6bc1b3136f
Create Date: 2026-12-10 02:12:42.121457

"""
from typing import Sequence, Union
from sqlalchemy.dialects import postgresql

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b180c4a143b2'
down_revision: Union[str, Sequence[str], None] = '1a6bc1b3136f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.add_column(
        "search_preferences",
        sa.Column(
            "priority_order",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )


def downgrade():
    op.drop_column(
        "search_preferences",
        "priority_order",
    )