"""The JSON API: each endpoint, and the shape of its errors."""

from datetime import timedelta

import pytest

from tests.conftest import TODAY
from tests.helpers import api_sign_in, book_id

BOOK_KEYS = {
    "id",
    "title",
    "author",
    "description",
    "available",
    "borrowed_by_me",
    "due_on",
    "overdue",
}


def error_code(response):
    body = response.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message"}
    return body["error"]["code"]


def test_sign_in_and_out(client):
    headers = api_sign_in(client)
    assert client.get("/api/my-books", headers=headers).json() == {"books": []}

    assert client.delete("/api/session", headers=headers).status_code == 204
    assert error_code(client.get("/api/my-books", headers=headers)) == "not_signed_in"


@pytest.mark.parametrize("username", ["reader", "nobody"])
def test_wrong_password_and_unknown_user_look_the_same(client, username):
    response = client.post("/api/session", json={"username": username, "password": "wrong"})

    assert response.status_code == 401
    assert error_code(response) == "invalid_credentials"


@pytest.mark.parametrize("header", [{}, {"Authorization": "Bearer nonsense"}])
def test_member_endpoints_need_a_good_token(client, header):
    for method, path in [
        ("get", "/api/my-books"),
        ("post", "/api/books/1/borrow"),
        ("post", "/api/books/1/return"),
        ("delete", "/api/session"),
    ]:
        response = getattr(client, method)(path, headers=header)
        assert (response.status_code, error_code(response)) == (401, "not_signed_in"), path


def test_anyone_can_list_search_and_filter(client):
    books = client.get("/api/books").json()["books"]
    available = client.get("/api/books?available=true").json()["books"]

    assert len(books) == 8 and set(books[0]) == BOOK_KEYS
    assert len(available) == 7
    assert [b["title"] for b in client.get("/api/books?q=soup").json()["books"]] == [
        "Soup for a Rainy Tuesday"
    ]
    assert client.get(f"/api/books/{books[0]['id']}").json() == books[0]


def test_borrow_then_return(client):
    headers = api_sign_in(client)
    book = book_id(client, "Soup for a Rainy Tuesday")

    borrowed = client.post(f"/api/books/{book}/borrow", headers=headers).json()
    assert borrowed["due_on"] == str(TODAY + timedelta(days=14))
    assert client.get("/api/my-books", headers=headers).json()["books"] == [borrowed]

    returned = client.post(f"/api/books/{book}/return", headers=headers).json()
    assert returned["available"] and returned["due_on"] is None


def test_the_seeded_late_book_is_overdue(client):
    books = client.get("/api/my-books", headers=api_sign_in(client, "reader2")).json()["books"]

    assert [(b["title"], b["overdue"]) for b in books] == [("The Night Bus to Elsewhere", True)]


def test_refusals_have_their_own_codes(client):
    reader = api_sign_in(client)
    taken = book_id(client, "The Night Bus to Elsewhere")

    for action, code in [("borrow", "book_unavailable"), ("return", "not_borrowed_by_you")]:
        response = client.post(f"/api/books/{taken}/{action}", headers=reader)
        assert (response.status_code, error_code(response)) == (409, code)

    response = client.post("/api/books/999/borrow", headers=reader)
    assert (response.status_code, error_code(response)) == (404, "book_not_found")


def test_the_librarian_adds_a_book(client):
    new = {"title": "  Gutters  ", "author": "Pim Quince"}

    refused = client.post("/api/books", json=new, headers=api_sign_in(client))
    assert (refused.status_code, error_code(refused)) == (403, "forbidden")

    added = client.post("/api/books", json=new, headers=api_sign_in(client, "librarian"))
    assert added.status_code == 201
    assert added.json()["title"] == "Gutters"
    assert client.get(f"/api/books/{added.json()['id']}").status_code == 200


@pytest.mark.parametrize(
    "new",
    [
        {"author": "Somebody"},
        {"title": "   ", "author": "Somebody"},
        {"title": "x" * 201, "author": "Somebody"},
        {"title": "nul\u0000", "author": "Somebody"},
        {"title": "New", "author": "Somebody", "available": False},
    ],
)
def test_a_bad_new_book_is_refused(client, new):
    response = client.post("/api/books", json=new, headers=api_sign_in(client, "librarian"))

    assert (response.status_code, error_code(response)) == (422, "invalid_request")


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [
        ("get", "/api/nothing", 404, "not_found"),
        ("put", "/api/books", 405, "method_not_allowed"),
        ("get", "/api/books/abc", 422, "invalid_request"),
        ("get", "/api/books/99999999999", 422, "invalid_request"),
    ],
)
def test_every_api_error_has_the_same_shape(client, method, path, status, code):
    response = getattr(client, method)(path)

    assert (response.status_code, error_code(response)) == (status, code)
