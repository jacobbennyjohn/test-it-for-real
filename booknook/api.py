"""The JSON API under /api. See docs/CONTRACT.md."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from booknook import auth, rules
from booknook.db import connect
from booknook.slow import maybe_delay

router = APIRouter(prefix="/api")
bearer = HTTPBearer(auto_error=False)

# No NUL characters: PostgreSQL cannot store them.
Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$"),
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2000, pattern=r"^[^\x00]*$")
]
BookId = Annotated[int, Path(ge=1, le=rules.MAX_ID)]


class Credentials(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=200)


class NewBook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    author: Title
    description: Description = ""


def optional_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> auth.User | None:
    """No Authorization header means a visitor. A bad or old token is an error."""
    if credentials is None:
        if "authorization" in request.headers:
            raise rules.RuleError("not_signed_in")
        return None
    with connect(request.app.state.settings.database_url) as conn:
        user = auth.find_user(conn, credentials.credentials, "api")
    if user is None:
        raise rules.RuleError("not_signed_in")
    return user


def signed_in(user: Annotated[auth.User | None, Depends(optional_user)]) -> auth.User:
    if user is None:
        raise rules.RuleError("not_signed_in")
    return user


Visitor = Annotated[auth.User | None, Depends(optional_user)]
Member = Annotated[auth.User, Depends(signed_in)]


def database(request: Request):
    return connect(request.app.state.settings.database_url)


def today(request: Request):
    return request.app.state.clock.today()


@router.post("/session")
def create_session(request: Request, credentials: Credentials):
    with database(request) as conn:
        token = auth.sign_in(conn, credentials.username, credentials.password, "api")
        user = auth.find_user(conn, token, "api")
    return {
        "token": token,
        "user": {
            "username": user.username,
            "display_name": user.display_name,
            "role": user.role,
        },
    }


@router.delete("/session", status_code=204)
def delete_session(
    request: Request,
    user: Member,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
):
    with database(request) as conn:
        auth.sign_out(conn, credentials.credentials)
    return Response(status_code=204)


@router.get("/books")
def list_books(request: Request, user: Visitor, q: str = "", available: bool = False):
    maybe_delay(request.app.state.settings.bugs)
    with database(request) as conn:
        books = rules.list_books(conn, user and user.id, today(request), q, available)
    return {"books": [asdict(book) for book in books]}


@router.get("/books/{book_id}")
def get_book(request: Request, user: Visitor, book_id: BookId):
    with database(request) as conn:
        return asdict(rules.get_book(conn, book_id, user and user.id, today(request)))


@router.post("/books", status_code=201)
def add_book(request: Request, user: Member, book: NewBook):
    with database(request) as conn:
        added = rules.add_book(
            conn, user.role, book.title, book.author, book.description, today(request)
        )
    return asdict(added)


@router.post("/books/{book_id}/borrow")
def borrow(request: Request, user: Member, book_id: BookId):
    bugs = request.app.state.settings.bugs
    with database(request) as conn:
        return asdict(rules.borrow(conn, book_id, user.id, today(request), bugs))


@router.post("/books/{book_id}/return")
def return_book(request: Request, user: Member, book_id: BookId):
    with database(request) as conn:
        return asdict(rules.return_book(conn, book_id, user.id, today(request)))


@router.get("/my-books")
def my_books(request: Request, user: Member):
    with database(request) as conn:
        books = rules.my_books(conn, user.id, today(request))
    return {"books": [asdict(book) for book in books]}
