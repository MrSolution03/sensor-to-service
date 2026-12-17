"""Tests use a real PostgreSQL. The name of the database must end in _test: it is emptied."""

import os
from pathlib import Path

import pytest

URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://course:course@localhost:5432/course_test"
)
if not URL.rsplit("/", 1)[-1].split("?")[0].endswith("_test"):
    raise SystemExit("TEST_DATABASE_URL must name a database that ends in _test.")
os.environ.update(
    DATABASE_URL=URL, ENVIRONMENT="development", ALLOWED_HOSTS="*", ALLOW_REGISTRATION="true"
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import get_engine  # noqa: E402
from app.main import create_app  # noqa: E402

INI = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))


@pytest.fixture(scope="session")
def apps():
    """Two separate copies of the API, as in production, with one database."""
    with get_engine().begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(INI, "head")
    command.check(INI)  # the tables match the models
    return create_app(), create_app()


@pytest.fixture
def client(apps):
    with get_engine().begin() as c:
        c.execute(text("TRUNCATE users, rate_limits CASCADE"))
    return TestClient(apps[0])


@pytest.fixture
def sign_up(apps, client):
    def make(name, app=0):
        c = TestClient(apps[app])
        r = c.post(
            "/api/auth/register",
            json={
                "email": f"{name}@example.com",
                "display_name": name,
                "password": f"long password {name}",
            },
        )
        assert r.status_code == 201, r.text
        return c

    return make
