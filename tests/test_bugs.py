"""One test per planted bug: you can see it when it is on, and not when it is off."""

import re
import time
from datetime import timedelta

import pytest

from booknook import slow
from tests.conftest import TODAY
from tests.helpers import api_sign_in, book_id, collide, web_sign_in

ON_AND_OFF = pytest.mark.parametrize("on", [True, False], ids=["on", "off"])


@ON_AND_OFF
def test_slow_list(make_client, monkeypatch, on):
    # The real delay is random. Fix it here, so the test is not.
    ranges = []
    monkeypatch.setattr(slow.random, "uniform", lambda low, high: ranges.append((low, high)) or 0.5)
    client = make_client(bugs={"slow-list"} if on else ())

    for path in ("/", "/api/books"):
        start = time.monotonic()
        assert client.get(path).status_code == 200
        assert (time.monotonic() - start >= 0.5) is on

    assert ranges == ([(0, 3), (0, 3)] if on else [])


@ON_AND_OFF
def test_double_borrow(make_client, database_url, on):
    client = make_client(bugs={"double-borrow"} if on else ())
    book = book_id(client, "The Allotment Detective")
    readers = [api_sign_in(client, name) for name in ("reader", "reader2")]

    responses = collide(
        database_url,
        [book],
        *[lambda h=h: client.post(f"/api/books/{book}/borrow", headers=h) for h in readers],
    )

    # With the bug, both are told they have the book. Only one of them really does.
    assert sorted(r.status_code for r in responses) == ([200, 200] if on else [200, 409])


@ON_AND_OFF
def test_off_by_one_due(make_client, on):
    client = make_client(bugs={"off-by-one-due"} if on else ())
    book = book_id(client, "Soup for a Rainy Tuesday")

    borrowed = client.post(f"/api/books/{book}/borrow", headers=api_sign_in(client)).json()

    assert borrowed["due_on"] == str(TODAY + timedelta(days=13 if on else 14))


@ON_AND_OFF
def test_dead_link(make_client, on):
    client = make_client(bugs={"dead-link"} if on else ())
    link = re.search(r'<a href="([^"]+)">Privacy</a>', client.get("/").text).group(1)

    assert client.get(link).status_code == (404 if on else 200)


@ON_AND_OFF
def test_moved_button(make_client, on):
    """Checks the switch is wired up. Seeing where the button lands takes a browser."""
    client = make_client(bugs={"moved-button"} if on else ())
    web_sign_in(client)
    page = client.get(f"/books/{book_id(client, 'Soup for a Rainy Tuesday')}").text

    assert ('<body class="bug-moved-button">' in page) is on
    assert 'class="borrow">Borrow</button>' in page
    assert ".bug-moved-button .borrow" in client.get("/static/style.css").text
