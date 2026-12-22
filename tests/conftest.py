import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from config import TestConfig
from database.db import get_db
from database.models import create_user


@pytest.fixture
def app(tmp_path):
    app = create_app(TestConfig, database_path=tmp_path / "test.db")
    app.config.update(Q_EPSILON=0.0)
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user_id(app):
    with app.app_context():
        return create_user("测试学习者")


@pytest.fixture
def selected_client(client, user_id):
    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


@pytest.fixture
def db(app):
    with app.app_context():
        yield get_db()

