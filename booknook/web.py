"""The HTML pages. Signing in uses a cookie, and every form carries a CSRF token."""

import secrets
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from booknook import auth, rules
from booknook.db import connect
from booknook.slow import maybe_delay

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

SESSION_COOKIE = "booknook_session"
# Used only on the sign-in form, before there is a session to hold a token.
CSRF_COOKIE = "booknook_csrf"

NOTICES = {
    "borrowed": "You borrowed this book.",
    "returned": "You returned this book.",
    "added": "The book was added.",
}


def database(request: Request):
    return connect(request.app.state.settings.database_url)


def today(request: Request):
    return request.app.state.clock.today()


def current_user(request: Request) -> auth.User | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    with database(request) as conn:
        return auth.find_user(conn, token, "web")


Visitor = Annotated[auth.User | None, Depends(current_user)]


def check_csrf(expected: str | None, received: str) -> None:
    if not expected or not secrets.compare_digest(expected.encode(), received.encode()):
        raise HTTPException(403, "This form has expired. Go back, reload the page and try again.")


def checked_user(
    request: Request, user: Visitor, csrf_token: Annotated[str, Form()] = ""
) -> auth.User:
    """The signed-in user submitting a form, after the CSRF check."""
    if user is None:
        raise rules.RuleError("not_signed_in")
    check_csrf(user.csrf_token, csrf_token)
    return user


Submitter = Annotated[auth.User, Depends(checked_user)]


def librarian(user: Visitor) -> auth.User:
    if user is None:
        raise rules.RuleError("not_signed_in")
    if not user.is_librarian:
        raise rules.RuleError("forbidden")
    return user


def render(request: Request, name: str, user: auth.User | None, status: int = 200, **context):
    context.update(
        user=user,
        bugs=request.app.state.settings.bugs,
        notice=NOTICES.get(request.query_params.get("notice", "")),
    )
    context.setdefault("csrf_token", user.csrf_token if user else "")
    error = rules.RuleError.MESSAGES.get(request.query_params.get("error", ""))
    context.setdefault("error", error[1] if error else None)
    return templates.TemplateResponse(request, name, context, status_code=status)


def redirect(path: str, **query: str) -> RedirectResponse:
    """303 makes the browser follow with a GET, so reloading never repeats a form."""
    return RedirectResponse(f"{path}?{urlencode(query)}" if query else path, status_code=303)


@router.get("/")
def book_list(request: Request, user: Visitor, q: str = "", available: bool = False):
    maybe_delay(request.app.state.settings.bugs)
    with database(request) as conn:
        books = rules.list_books(conn, user and user.id, today(request), q, available)
    return render(request, "books.html", user, books=books, q=q, available=available)


@router.get("/books/new")
def new_book(request: Request, user: Annotated[auth.User, Depends(librarian)]):
    return render(request, "new_book.html", user, values={})


@router.post("/books")
def add_book(
    request: Request,
    user: Submitter,
    title: Annotated[str, Form()] = "",
    author: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
):
    librarian(user)
    values = {
        "title": title.replace("\x00", "").strip(),
        "author": author.replace("\x00", "").strip(),
        "description": description.replace("\x00", "").replace("\r\n", "\n").strip(),
    }
    problem = None
    if not values["title"] or not values["author"]:
        problem = "Title and author are required."
    elif max(len(values["title"]), len(values["author"])) > 200:
        problem = "Title and author can be at most 200 characters."
    elif len(values["description"]) > 2000:
        problem = "Description can be at most 2000 characters."
    if problem:
        return render(request, "new_book.html", user, status=422, values=values, error=problem)
    with database(request) as conn:
        book = rules.add_book(conn, user.role, **values, today=today(request))
    return redirect(f"/books/{book.id}", notice="added")


@router.get("/books/{book_id}")
def book_page(request: Request, user: Visitor, book_id: int):
    if not 1 <= book_id <= rules.MAX_ID:
        raise rules.RuleError("book_not_found")
    with database(request) as conn:
        book = rules.get_book(conn, book_id, user and user.id, today(request))
    return render(request, "book.html", user, book=book)


@router.post("/books/{book_id}/borrow")
def borrow(request: Request, user: Submitter, book_id: int):
    if not 1 <= book_id <= rules.MAX_ID:
        raise rules.RuleError("book_not_found")
    bugs = request.app.state.settings.bugs
    try:
        with database(request) as conn:
            rules.borrow(conn, book_id, user.id, today(request), bugs)
    except rules.RuleError as error:
        if error.code == "book_not_found":
            raise
        return redirect(f"/books/{book_id}", error=error.code)
    return redirect(f"/books/{book_id}", notice="borrowed")


@router.post("/books/{book_id}/return")
def return_book(request: Request, user: Submitter, book_id: int):
    if not 1 <= book_id <= rules.MAX_ID:
        raise rules.RuleError("book_not_found")
    try:
        with database(request) as conn:
            rules.return_book(conn, book_id, user.id, today(request))
    except rules.RuleError as error:
        if error.code == "book_not_found":
            raise
        return redirect(f"/books/{book_id}", error=error.code)
    return redirect(f"/books/{book_id}", notice="returned")


@router.get("/my-books")
def my_books(request: Request, user: Visitor):
    if user is None:
        raise rules.RuleError("not_signed_in")
    with database(request) as conn:
        books = rules.my_books(conn, user.id, today(request))
    return render(request, "my_books.html", user, books=books, limit=rules.LOAN_LIMIT)


def sign_in_page(request: Request, status: int = 200, **context):
    token = request.cookies.get(CSRF_COOKIE) or secrets.token_urlsafe(32)
    response = render(request, "sign_in.html", None, status=status, csrf_token=token, **context)
    response.set_cookie(CSRF_COOKIE, token, httponly=True, samesite="lax")
    return response


@router.get("/sign-in")
def sign_in_form(request: Request, user: Visitor):
    if user:
        return redirect("/")
    return sign_in_page(request)


@router.post("/sign-in")
def sign_in(
    request: Request,
    username: Annotated[str, Form()] = "",
    password: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
):
    check_csrf(request.cookies.get(CSRF_COOKIE), csrf_token)
    try:
        with database(request) as conn:
            token = auth.sign_in(conn, username, password, "web")
            old = request.cookies.get(SESSION_COOKIE)
            if old:
                auth.sign_out(conn, old)
    except rules.RuleError as error:
        return sign_in_page(request, status=401, error=error.message, username=username)
    response = redirect("/")
    response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE)
    return response


@router.post("/sign-out")
def sign_out(request: Request, user: Submitter):
    with database(request) as conn:
        auth.sign_out(conn, request.cookies[SESSION_COOKIE])
    response = redirect("/")
    response.delete_cookie(SESSION_COOKIE)
    return response


@router.get("/privacy")
def privacy(request: Request, user: Visitor):
    # PLANTED BUG `dead-link`: the footer still links here.
    if "dead-link" in request.app.state.settings.bugs:
        raise HTTPException(404)
    return render(request, "privacy.html", user)
