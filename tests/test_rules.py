"""The lending rules, called directly, without any web layer."""

from datetime import timedelta

import pytest

from booknook import db, rules
from tests.conftest import TODAY


@pytest.fixture
def conn(database_url):
    with db.connect(database_url) as connection:
        yield connection


def user_id(conn, username):
    return conn.execute("SELECT id FROM users WHERE username = %s", (username,)).fetchone()["id"]


@pytest.fixture
def reader(conn):
    return user_id(conn, "reader")


@pytest.fixture
def reader2(conn):
    return user_id(conn, "reader2")


def free_books(conn):
    return [book.id for book in rules.list_books(conn, None, TODAY, available_only=True)]


def refused(code):
    return pytest.raises(rules.RuleError, check=lambda error: error.code == code)


def test_a_borrowed_book_is_due_in_14_days(conn, reader):
    book = rules.borrow(conn, free_books(conn)[0], reader, TODAY)

    assert book.borrowed_by_me
    assert not book.available
    assert book.due_on == TODAY + timedelta(days=14)


def test_one_book_has_one_borrower(conn, reader, reader2):
    book = free_books(conn)[0]
    rules.borrow(conn, book, reader, TODAY)

    with refused("book_unavailable"):
        rules.borrow(conn, book, reader2, TODAY)


def test_borrowing_your_own_book_again_is_refused(conn, reader):
    book = free_books(conn)[0]
    rules.borrow(conn, book, reader, TODAY)

    with refused("already_yours"):
        rules.borrow(conn, book, reader, TODAY)


def test_a_reader_can_have_three_books_and_no_more(conn, reader):
    first, second, third, fourth = free_books(conn)[:4]
    for book in (first, second, third):
        rules.borrow(conn, book, reader, TODAY)

    with refused("loan_limit"):
        rules.borrow(conn, fourth, reader, TODAY)

    rules.return_book(conn, first, reader, TODAY)
    assert rules.borrow(conn, fourth, reader, TODAY).borrowed_by_me


def test_only_the_borrower_can_return_a_book(conn, reader, reader2):
    book = free_books(conn)[0]
    rules.borrow(conn, book, reader, TODAY)

    with refused("not_borrowed_by_you"):
        rules.return_book(conn, book, reader2, TODAY)
    assert rules.return_book(conn, book, reader, TODAY).available


def test_a_book_is_overdue_only_after_its_due_date(conn, reader):
    rules.borrow(conn, free_books(conn)[0], reader, TODAY)
    due = TODAY + timedelta(days=14)

    assert not rules.my_books(conn, reader, due)[0].overdue
    assert rules.my_books(conn, reader, due + timedelta(days=1))[0].overdue


def test_other_peoples_due_dates_are_private(conn, reader):
    out = next(b for b in rules.list_books(conn, reader, TODAY) if not b.available)

    assert (out.borrowed_by_me, out.due_on, out.overdue) == (False, None, False)


@pytest.mark.parametrize(
    ("search", "expected"),
    [
        ("moss", ["A Beginner's Guide to Moss"]),
        ("FERNSBY", ["The Clockmaker's Second Daughter", "The Lantern Keeper's Almanac"]),
        ("%", []),
        ("_", []),
    ],
)
def test_search_matches_title_or_author_as_plain_text(conn, search, expected):
    assert [book.title for book in rules.list_books(conn, None, TODAY, search)] == expected


def test_only_the_librarian_can_add_a_book(conn):
    with refused("forbidden"):
        rules.add_book(conn, "reader", "New", "Somebody", "", TODAY)
    assert rules.add_book(conn, "librarian", "New", "Somebody", "", TODAY).available
