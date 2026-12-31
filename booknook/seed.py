"""Demo data. Every password here is a fake that is safe to publish."""

from datetime import date, timedelta

import psycopg

from booknook.passwords import hash_password

# (username, display name, DEMO password, role)
USERS = [
    ("reader", "Demo Reader", "demo-reader-password", "reader"),
    ("reader2", "Second Reader", "demo-reader2-password", "reader"),
    ("librarian", "Demo Librarian", "demo-librarian-password", "librarian"),
]

# (title, author, description). All invented.
BOOKS = [
    (
        "The Lantern Keeper's Almanac",
        "Ottilie Fernsby",
        "A year of tides, weather and small repairs at a lighthouse.",
    ),
    (
        "Soup for a Rainy Tuesday",
        "Barnaby Quillfeather",
        "Forty soups that use what is already in the cupboard.",
    ),
    ("The Allotment Detective", "Perpetua Marrowby", "Someone is stealing the prize courgettes."),
    (
        "Maps of Nowhere in Particular",
        "Ignatius Plumtree",
        "Hand-drawn maps of towns that do not exist.",
    ),
    (
        "A Beginner's Guide to Moss",
        "Clementine Dewhurst",
        "What grows on your wall, and why that is fine.",
    ),
    (
        "The Night Bus to Elsewhere",
        "Fitzgerald Umberly",
        "Eleven strangers and one very long diversion.",
    ),
    ("Knots You Will Actually Use", "Winifred Spindle", "Six knots, explained slowly."),
    (
        "The Clockmaker's Second Daughter",
        "Ottilie Fernsby",
        "A family workshop and a clock that runs backwards.",
    ),
]

# One book is out, and late, so the overdue mark has something to show.
SEEDED_LOAN_TITLE = "The Night Bus to Elsewhere"


def seed(conn: psycopg.Connection, today: date) -> None:
    for username, display_name, password, role in USERS:
        conn.execute(
            "INSERT INTO users (username, display_name, password_hash, role) "
            "VALUES (%s, %s, %s, %s)",
            (username, display_name, hash_password(password), role),
        )
    for book in BOOKS:
        conn.execute("INSERT INTO books (title, author, description) VALUES (%s, %s, %s)", book)
    borrowed_on = today - timedelta(days=20)
    conn.execute(
        "UPDATE books SET borrower_id = (SELECT id FROM users WHERE username = 'reader2'), "
        "borrowed_on = %s, due_on = %s WHERE title = %s",
        (borrowed_on, borrowed_on + timedelta(days=14), SEEDED_LOAN_TITLE),
    )
