"""add user vacancies

Revision ID: 7d51c6e2a840
Revises: b180c4a143b2
"""

from alembic import op
import sqlalchemy as sa

revision = '7d51c6e2a840'
down_revision = 'b180c4a143b2'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'user_vacancies',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('vacancy_id', sa.Integer(), sa.ForeignKey('vacancies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('decision', sa.String(20), nullable=False),
        sa.Column('status', sa.String(30), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('user_id', 'vacancy_id', name='uq_user_vacancy'),
    )
    op.create_index('ix_user_vacancies_user_id', 'user_vacancies', ['user_id'])


def downgrade():
    op.drop_index('ix_user_vacancies_user_id', table_name='user_vacancies')
    op.drop_table('user_vacancies')
