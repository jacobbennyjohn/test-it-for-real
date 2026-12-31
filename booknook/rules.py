"""The lending rules. The pages and the API both go through these functions."""

import time
from dataclasses import dataclass
from datetime import date, timedelta

import psycopg

LOAN_DAYS = 14
LOAN_LIMIT = 3
MAX_ID = 2_147_483_647  # the largest id PostgreSQL's integer type can hold


class RuleError(Exception):
    """A request the rules refuse. `code` is stable; tests and clients can rely on it."""

    MESSAGES = {
        "not_signed_in": (401, "Please sign in first."),
        "invalid_credentials": (401, "Wrong username or password."),
        "forbidden": (403, "Only the librarian can do that."),
        "book_not_found": (404, "There is no such book."),
        "book_unavailable": (409, "Someone else has borrowed this book."),
        "already_yours": (409, "You have already borrowed this book."),
        "loan_limit": (409, f"You already have {LOAN_LIMIT} books. Return one first."),
        "not_borrowed_by_you": (409, "You have not borrowed this book."),
    }

    def __init__(self, code: str) -> None:
        self.code = code
        self.status, self.message = self.MESSAGES[code]
        super().__init__(self.message)


@dataclass(frozen=True)
class Book:
    """A book as one particular visitor sees it. Other people's due dates stay private."""

    id: int
    title: str
    author: str
    description: str
    available: bool
    borrowed_by_me: bool
    due_on: date | None
    overdue: bool


def _view(row: dict, user_id: int | None, today: date) -> Book:
    mine = user_id is not None and row["borrower_id"] == user_id
    return Book(
        id=row["id"],
        title=row["title"],
        author=row["author"],
        description=row["description"],
        available=row["borrower_id"] is None,
        borrowed_by_me=mine,
        due_on=row["due_on"] if mine else None,
        overdue=mine and today > row["due_on"],
    )


def list_books(
    conn: psycopg.Connection,
    user_id: int | None,
    today: date,
    search: str = "",
    available_only: bool = False,
) -> list[Book]:
    """Search matches part of a title or an author, ignoring case."""
    search = search.replace("\x00", "").strip()
    pattern = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    rows = conn.execute(
        "SELECT * FROM books WHERE (title ILIKE %(p)s OR author ILIKE %(p)s) "
        "AND (NOT %(available)s OR borrower_id IS NULL) ORDER BY title, id",
        {"p": pattern, "available": available_only},
    ).fetchall()
    return [_view(row, user_id, today) for row in rows]


def get_book(conn: psycopg.Connection, book_id: int, user_id: int | None, today: date) -> Book:
    row = conn.execute("SELECT * FROM books WHERE id = %s", (book_id,)).fetchone()
    if row is None:
        raise RuleError("book_not_found")
    return _view(row, user_id, today)


def my_books(conn: psycopg.Connection, user_id: int, today: date) -> list[Book]:
    rows = conn.execute(
        "SELECT * FROM books WHERE borrower_id = %s ORDER BY due_on, title", (user_id,)
    ).fetchall()
    return [_view(row, user_id, today) for row in rows]


def borrow(
    conn: psycopg.Connection,
    book_id: int,
    user_id: int,
    today: date,
    bugs: frozenset[str] = frozenset(),
) -> Book:
    # Lock this reader's row, so two borrows by the same reader take turns
    # and cannot both slip under the limit.
    conn.execute("SELECT id FROM users WHERE id = %s FOR NO KEY UPDATE", (user_id,))

    book = get_book(conn, book_id, user_id, today)
    if book.borrowed_by_me:
        raise RuleError("already_yours")
    if not book.available:
        raise RuleError("book_unavailable")
    if len(my_books(conn, user_id, today)) >= LOAN_LIMIT:
        raise RuleError("loan_limit")

    days = LOAN_DAYS - 1 if "off-by-one-due" in bugs else LOAN_DAYS
    update = "UPDATE books SET borrower_id = %s, borrowed_on = %s, due_on = %s WHERE id = %s"
    if "double-borrow" in bugs:
        # PLANTED BUG: trust the check above. The pause makes the race easy to hit by hand.
        time.sleep(1)
    else:
        # The database checks "still free?" and writes in one step. If another reader
        # got there first, this waits for them to finish and then matches no row.
        update += " AND borrower_id IS NULL"

    cursor = conn.execute(update, (user_id, today, today + timedelta(days=days), book_id))
    if cursor.rowcount == 0:
        raise RuleError("book_unavailable")
    return get_book(conn, book_id, user_id, today)


def return_book(conn: psycopg.Connection, book_id: int, user_id: int, today: date) -> Book:
    cursor = conn.execute(
        "UPDATE books SET borrower_id = NULL, borrowed_on = NULL, due_on = NULL "
        "WHERE id = %s AND borrower_id = %s",
        (book_id, user_id),
    )
    book = get_book(conn, book_id, user_id, today)  # raises book_not_found
    if cursor.rowcount == 0:
        raise RuleError("not_borrowed_by_you")
    return book


def add_book(
    conn: psycopg.Connection,
    role: str,
    title: str,
    author: str,
    description: str,
    today: date,
) -> Book:
    if role != "librarian":
        raise RuleError("forbidden")
    row = conn.execute(
        "INSERT INTO books (title, author, description) VALUES (%s, %s, %s) RETURNING *",
        (title, author, description),
    ).fetchone()
    return _view(row, None, today)
