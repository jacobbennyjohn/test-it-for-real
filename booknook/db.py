"""Connecting to PostgreSQL, creating the tables and resetting the demo data."""

from datetime import date
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from booknook.seed import seed

SCHEMA = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")


def connect(database_url: str) -> psycopg.Connection:
    """One connection per request. `with connect(...)` commits, or rolls back on an error."""
    return psycopg.connect(database_url, row_factory=dict_row)


def prepare(database_url: str, today: date) -> None:
    """Create missing tables, and seed an empty database. Safe to run on every start."""
    with connect(database_url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(1)")
        conn.execute(SCHEMA)
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None:
            seed(conn, today)


def reset(database_url: str, today: date) -> None:
    """Throw everything away and seed again. Only the test-mode endpoint calls this."""
    with connect(database_url) as conn:
        conn.execute("TRUNCATE sessions, books, users RESTART IDENTITY")
        seed(conn, today)
