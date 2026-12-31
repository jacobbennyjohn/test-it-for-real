"""The HTML pages: cookies, CSRF, and the test-only reset."""

from datetime import date

import pytest

from booknook.settings import Settings
from tests.helpers import api_sign_in, book_id, csrf_token, web_sign_in


def test_sign_in_borrow_return_and_sign_out(client):
    token = web_sign_in(client)
    book = book_id(client, "Soup for a Rainy Tuesday")

    response = client.post(f"/books/{book}/borrow", data={"csrf_token": token})
    assert response.headers["location"] == f"/books/{book}?notice=borrowed"
    assert "16 March 2026" in client.get("/my-books").text

    response = client.post(f"/books/{book}/return", data={"csrf_token": token})
    assert response.headers["location"] == f"/books/{book}?notice=returned"
    assert "You have not borrowed any books" in client.get("/my-books").text

    client.post("/sign-out", data={"csrf_token": token})
    assert client.get("/my-books").headers["location"] == "/sign-in"


def test_a_refused_borrow_says_why(client):
    token = web_sign_in(client)
    book = book_id(client, "The Night Bus to Elsewhere")

    response = client.post(f"/books/{book}/borrow", data={"csrf_token": token})

    assert "Someone else has borrowed this book." in client.get(response.headers["location"]).text


@pytest.mark.parametrize("forged", [{}, {"csrf_token": "guessed"}, {"csrf_token": "é"}])
def test_forms_without_the_right_csrf_token_change_nothing(client, forged):
    web_sign_in(client)
    book = book_id(client, "Soup for a Rainy Tuesday")

    for path in (f"/books/{book}/borrow", f"/books/{book}/return", "/books", "/sign-out"):
        assert client.post(path, data=forged).status_code == 403, path
    assert client.get(f"/api/books/{book}").json()["available"]
    assert client.get("/my-books").status_code == 200


def test_the_sign_in_form_checks_csrf_too(client):
    client.get("/sign-in")
    response = client.post(
        "/sign-in", data={"username": "reader", "password": "demo-reader-password"}
    )

    assert response.status_code == 403
    assert "booknook_session" not in client.cookies


def test_wrong_password_stays_on_the_form(client):
    token = csrf_token(client.get("/sign-in").text)
    response = client.post(
        "/sign-in", data={"username": "reader", "password": "no", "csrf_token": token}
    )

    assert response.status_code == 401
    assert "Wrong username or password." in response.text


def test_an_api_token_is_not_a_cookie_and_a_cookie_is_not_a_token(client):
    api_token = api_sign_in(client)["Authorization"].split()[1]
    client.cookies.set("booknook_session", api_token)
    assert client.get("/my-books").status_code == 303

    client.cookies.clear()
    web_sign_in(client)
    cookie = client.cookies["booknook_session"]
    response = client.get("/api/my-books", headers={"Authorization": f"Bearer {cookie}"})
    assert response.status_code == 401


def test_only_the_librarian_sees_and_uses_the_add_form(client):
    token = web_sign_in(client)
    assert client.get("/books/new").status_code == 403
    assert client.post("/books", data={"csrf_token": token}).status_code == 403

    client.post("/sign-out", data={"csrf_token": token})
    token = web_sign_in(client, "librarian")
    blank = client.post("/books", data={"csrf_token": token, "title": " ", "author": "A"})
    assert blank.status_code == 422 and "Title and author are required." in blank.text

    added = client.post("/books", data={"csrf_token": token, "title": "<b>", "author": "A"})
    assert "&lt;b&gt;" in client.get(added.headers["location"]).text


@pytest.mark.parametrize("path", ["/nothing", "/books/999", "/books/abc", "/books/99999999999"])
def test_missing_pages_are_friendly_404s(client, path):
    response = client.get(path)

    assert response.status_code == 404
    assert "There is no" in response.text


def test_reset_does_not_exist_without_test_mode(client):
    assert client.post("/test/reset").status_code == 404


def test_reset_restores_the_seed_and_can_pin_the_date(make_client, clock):
    client = make_client(test_mode=True)
    headers = api_sign_in(client)
    book = book_id(client, "Soup for a Rainy Tuesday")
    client.post(f"/api/books/{book}/borrow", headers=headers)

    response = client.post("/test/reset", json={"today": "2030-01-01"})
    assert response.json() == {"today": "2030-01-01"}
    assert clock.today() == date(2030, 1, 1)
    assert client.get(f"/api/books/{book}").json()["available"]
    assert client.get("/api/my-books", headers=headers).status_code == 401

    client.post("/test/reset")
    assert clock.pinned is None


def test_settings_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("BOOKNOOK_BUGS", " slow-list, dead-link,")
    monkeypatch.setenv("BOOKNOOK_TEST_MODE", "true")

    settings = Settings.from_env()

    assert settings.bugs == {"slow-list", "dead-link"}
    assert not settings.test_mode  # only "1" turns it on


def test_a_misspelled_bug_name_stops_the_app():
    with pytest.raises(ValueError, match="slow-lsit"):
        Settings(bugs=frozenset({"slow-lsit"}))
