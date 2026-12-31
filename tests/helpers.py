"""Small things several test files need."""

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import psycopg

from tests.conftest import PASSWORDS


def api_sign_in(client, username="reader"):
    """Return the headers that make an API request come from this user."""
    response = client.post(
        "/api/session", json={"username": username, "password": PASSWORDS[username]}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def csrf_token(html):
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def web_sign_in(client, username="reader"):
    """Sign in with the form, and return the CSRF token for later forms."""
    token = csrf_token(client.get("/sign-in").text)
    response = client.post(
        "/sign-in",
        data={"username": username, "password": PASSWORDS[username], "csrf_token": token},
    )
    assert response.status_code == 303, response.text
    return csrf_token(client.get("/").text)


def book_id(client, title):
    books = client.get("/api/books").json()["books"]
    return next(book["id"] for book in books if book["title"] == title)


def collide(database_url, book_ids, *attempts):
    """Run the attempts so they truly overlap, and return their results in order.

    We lock the books first. Each attempt reads, then has to wait for the lock.
    Once all of them are waiting we let go, so the outcome never depends on luck.
    """
    with ThreadPoolExecutor(len(attempts)) as pool:
        with psycopg.connect(database_url) as gate:
            gate.execute("SELECT 1 FROM books WHERE id = ANY(%s) FOR UPDATE", (list(book_ids),))
            futures = [pool.submit(attempt) for attempt in attempts]
            _wait_for_blocked(database_url, len(attempts), futures)
        return [future.result(timeout=10) for future in futures]


def _wait_for_blocked(database_url, count, futures):
    deadline = time.monotonic() + 10
    with psycopg.connect(database_url, autocommit=True) as watcher:
        while time.monotonic() < deadline:
            blocked = watcher.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = current_database() AND wait_event_type = 'Lock'"
            ).fetchone()[0]
            if blocked == count:
                return
            for future in futures:
                if future.done():
                    raise AssertionError(f"An attempt finished early: {future.result()}")
            threading.Event().wait(0.02)
    raise AssertionError("The attempts never overlapped")
