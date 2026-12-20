"""Temporary login limits."""
from alembic import op
import sqlalchemy as sa

revision = "ea310adc2601"
down_revision = "df21bc004f93"
branch_labels = depends_on = None


def upgrade():
    for field in ("failed_logins", "login_until"):
        op.add_column("users", sa.Column(field, sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    for field in ("failed_logins", "login_until"):
        op.drop_column("users", field)
