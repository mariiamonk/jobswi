"""Full descriptions and observed ranking impressions."""
from alembic import op
import sqlalchemy as sa

revision = 'ab37cd240201'
down_revision = 'e8f2a6c1d903'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('job_content',
        sa.Column('vacancy_id', sa.Integer, sa.ForeignKey('vacancies.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('payload', sa.JSON, nullable=False),
        sa.Column('fetched', sa.Integer, nullable=False))
    op.create_table('rank_exposures',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('vacancy_id', sa.Integer, sa.ForeignKey('vacancies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('profile_id', sa.Integer, sa.ForeignKey('search_preferences.id', ondelete='CASCADE'), nullable=False),
        sa.Column('batch', sa.String(32), nullable=False),
        sa.Column('position', sa.Integer, nullable=False),
        sa.Column('features', sa.JSON, nullable=False),
        sa.Column('shown', sa.Integer, nullable=False, index=True),
        sa.Column('details', sa.Integer),
        sa.Column('source_click', sa.Integer),
        sa.Column('outcome', sa.String(8)),
        sa.Column('decided', sa.Integer))


def downgrade():
    op.drop_table('rank_exposures')
    op.drop_table('job_content')
