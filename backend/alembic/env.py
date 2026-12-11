import os
from alembic import context
from sqlalchemy import create_engine, pool
from app.models import Base

config = context.config

def run_migrations(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    context.configure(url=os.environ['DATABASE_URL'], target_metadata=Base.metadata, literal_binds=True, dialect_opts={'paramstyle': 'named'})
    with context.begin_transaction():
        context.run_migrations()
else:
    connection = config.attributes.get('connection')
    if connection is not None:
        run_migrations(connection)
    else:
        engine = create_engine(os.environ['DATABASE_URL'], poolclass=pool.NullPool, hide_parameters=True)
        with engine.connect() as conn:
            run_migrations(conn)
        engine.dispose()
