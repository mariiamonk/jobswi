"""Optional free-text description of the desired work."""
from alembic import op
import sqlalchemy as sa

revision = 'ce0a413717bd'
down_revision = 'ab37cd240201'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('search_preferences', sa.Column('focus', sa.String(400), nullable=True))


def downgrade():
    op.drop_column('search_preferences', 'focus')
