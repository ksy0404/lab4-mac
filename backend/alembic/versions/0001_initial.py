"""Create users and resources, seed four synthetic documents."""
from alembic import op
import sqlalchemy as sa

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('login', sa.String(32), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('clearance', sa.String(16), nullable=False, server_default='public'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("clearance IN ('public','internal','confidential','secret')", name='ck_users_clearance'))
    op.create_index('ix_users_login', 'users', ['login'], unique=True)
    resources = op.create_table('resources',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(160), nullable=False),
        sa.Column('classification', sa.String(16), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.CheckConstraint("classification IN ('public','internal','confidential','secret')", name='ck_resources_classification'))
    op.bulk_insert(resources, [
        {'title': 'Общая информация', 'classification': 'public', 'content': 'Учебный документ: правила использования хранилища. Доступен всем зарегистрированным пользователям.'},
        {'title': 'Внутренний регламент', 'classification': 'internal', 'content': 'Учебный документ: внутренние правила работы сотрудников и порядок обработки заявок.'},
        {'title': 'Финансовая документация', 'classification': 'confidential', 'content': 'Учебный документ: условный бюджет проекта — 250 000 единиц. Данные вымышлены.'},
        {'title': 'Секретный документ', 'classification': 'secret', 'content': 'Учебный документ: условный план проекта «Север». Не содержит реальных секретных сведений.'},
    ])


def downgrade():
    op.drop_table('resources')
    op.drop_index('ix_users_login', table_name='users')
    op.drop_table('users')
