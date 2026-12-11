import os
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.config import Settings
from app.main import create_app
from app.models import User


@pytest.fixture(scope='session')
def engine(tmp_path_factory):
    url = os.getenv('TEST_DATABASE_URL') or f"sqlite:///{tmp_path_factory.mktemp('lab4') / 'test.db'}"
    parsed = make_url(url)
    if parsed.get_backend_name() != 'sqlite' and (parsed.get_backend_name() != 'postgresql' or parsed.database != 'lab4_test'):
        raise RuntimeError('Refusing to run destructive tests outside lab4_test')
    live_url = os.getenv('DATABASE_URL')
    if live_url and make_url(live_url).database == parsed.database:
        raise RuntimeError('Test database must differ from application database')
    engine = create_engine(url, hide_parameters=True)
    cfg = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    with engine.begin() as conn:
        cfg.attributes['connection'] = conn
        command.upgrade(cfg, 'head')
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    with Session(engine) as db:
        db.execute(delete(User))
        db.commit()
    settings = Settings(database_url=str(engine.url), secret_key='test-only-key-' * 4,
                        argon2_time_cost=2, argon2_memory_cost=19456, argon2_parallelism=1)
    with TestClient(create_app(settings, engine)) as c:
        yield c


@pytest.fixture
def grant(engine):
    def apply(login, level):
        with Session(engine) as db:
            db.execute(update(User).where(User.login == login).values(clearance=level))
            db.commit()
    return apply
