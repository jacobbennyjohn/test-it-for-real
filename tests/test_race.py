"""Two requests at the same moment. The database has to pick the winner."""

from booknook import rules
from tests.helpers import api_sign_in, book_id, collide


def test_two_readers_borrow_the_same_book_and_exactly_one_wins(client, database_url):
    book = book_id(client, "The Allotment Detective")
    readers = [api_sign_in(client, name) for name in ("reader", "reader2")]

    responses = collide(
        database_url,
        [book],
        *[lambda h=h: client.post(f"/api/books/{book}/borrow", headers=h) for h in readers],
    )

    assert sorted(response.status_code for response in responses) == [200, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert loser.json()["error"]["code"] == "book_unavailable"
    mine = [client.get("/api/my-books", headers=h).json()["books"] for h in readers]
    assert sum(found["id"] == book for books in mine for found in books) == 1


def test_one_reader_cannot_pass_the_limit_by_borrowing_two_at_once(client, database_url):
    reader = api_sign_in(client)
    books = [b["id"] for b in client.get("/api/books?available=true").json()["books"]][:4]
    for book in books[:2]:
        assert client.post(f"/api/books/{book}/borrow", headers=reader).status_code == 200

    responses = collide(
        database_url,
        books[2:],
        *[lambda b=b: client.post(f"/api/books/{b}/borrow", headers=reader) for b in books[2:]],
    )

    assert sorted(response.status_code for response in responses) == [200, 409]
    assert len(client.get("/api/my-books", headers=reader).json()["books"]) == rules.LOAN_LIMIT
