"""Shared fixtures. Docker must be running: the tests start their own PostgreSQL."""

from contextlib import ExitStack
from datetime import date

import pytest
from fastapi.testclient import TestClient
from testcontainers.community.postgres import PostgresContainer

from booknook import db
from booknook.clock import Clock
from booknook.main import create_app
from booknook.seed import USERS
from booknook.settings import Settings

TODAY = date(2026, 3, 2)
PASSWORDS = {username: password for username, _, password, _ in USERS}


@pytest.fixture(scope="session")
def postgres_url():
    with PostgresContainer("postgres:17.12-bookworm", driver=None) as postgres:
        yield postgres.get_connection_url()


@pytest.fixture
def database_url(postgres_url):
    """A freshly seeded database for each test."""
    db.prepare(postgres_url, TODAY)
    db.reset(postgres_url, TODAY)
    return postgres_url


@pytest.fixture
def clock():
    return Clock(pinned=TODAY)


@pytest.fixture
def make_client(database_url, clock):
    """Build a test client; pass bugs={...} or test_mode=True to change the app."""
    with ExitStack() as stack:

        def make(bugs=(), test_mode=False):
            settings = Settings(database_url, test_mode=test_mode, bugs=frozenset(bugs))
            app = create_app(settings, clock)
            return stack.enter_context(TestClient(app, follow_redirects=False))

        yield make


@pytest.fixture
def client(make_client):
    return make_client()
