"""Per-source search diagnostics."""
from alembic import op
import sqlalchemy as sa

revision = 'df21bc004f93'
down_revision = 'ce0a413717bd'
branch_labels = depends_on = None


def upgrade():
    op.create_table('feed_runs',sa.Column('id',sa.Integer,primary_key=True),
        sa.Column('created',sa.Integer,nullable=False,index=True),
        sa.Column('source',sa.String(30),nullable=False),
        sa.Column('scanned',sa.Integer,nullable=False),
        sa.Column('returned',sa.Integer,nullable=False),
        sa.Column('elapsed_ms',sa.Integer,nullable=False),
        sa.Column('error',sa.String(40)),sa.Column('excluded',sa.JSON,nullable=False))


def downgrade():
    op.drop_table('feed_runs')
