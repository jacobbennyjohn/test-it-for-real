# Contract

What Book Nook promises to tests and to the mobile app. The base address is
`http://localhost:8080`.

## Rules

- A book has at most one borrower.
- A reader has at most 3 books. The same limit applies to the librarian.
- A loan lasts 14 days. A book is **overdue** from the day after its due date.
- When two people borrow the same book at the same moment, exactly one succeeds.
- Only the borrower can return a book. Only the librarian can add one.
- Dates are calendar days in UTC, written `YYYY-MM-DD` in the API.

## JSON API

Send request bodies as JSON. To act as a signed-in user, send
`Authorization: Bearer <token>`. A token works until you sign out or the data is reset.
The cookie used by the pages does not work here, and a token does not work as a cookie.

### The book object

```json
{
  "id": 4,
  "title": "Soup for a Rainy Tuesday",
  "author": "Barnaby Quillfeather",
  "description": "Forty soups that use what is already in the cupboard.",
  "available": false,
  "borrowed_by_me": true,
  "due_on": "2026-03-16",
  "overdue": false
}
```

`due_on` is `null` and `overdue` is `false` unless **you** are the borrower. Without a
token, `borrowed_by_me` is always `false`.

### Errors

Every error under `/api` has this shape. Test the `code`; the `message` may be reworded.

```json
{ "error": { "code": "book_unavailable", "message": "Someone else has borrowed this book." } }
```

| Status | `code` | When |
| --- | --- | --- |
| 401 | `not_signed_in` | A token is needed and missing, or the one sent is not valid |
| 401 | `invalid_credentials` | Wrong username or password |
| 403 | `forbidden` | Only the librarian can do that |
| 404 | `book_not_found` | No book has that id |
| 404 | `not_found` | No such endpoint |
| 405 | `method_not_allowed` | Wrong method for the endpoint |
| 409 | `book_unavailable` | Someone else has the book |
| 409 | `already_yours` | You already have the book |
| 409 | `loan_limit` | You already have 3 books |
| 409 | `not_borrowed_by_you` | You tried to return a book you do not have |
| 422 | `invalid_request` | A missing or bad field, id or parameter |

A token that is sent but not valid gives `401` even on endpoints that need no token.

### Endpoints

| Method and path | Token | Request | Success | Errors |
| --- | --- | --- | --- | --- |
| `POST /api/session` | no | `{"username": "...", "password": "..."}` | 200, session (below) | `invalid_credentials`, `invalid_request` |
| `DELETE /api/session` | yes | none | 204, no body | `not_signed_in` |
| `GET /api/books` | optional | query `q`, `available` | 200, `{"books": [book, ...]}` | `not_signed_in`, `invalid_request` |
| `GET /api/books/{id}` | optional | none | 200, book | `not_signed_in`, `book_not_found`, `invalid_request` |
| `POST /api/books` | librarian | new book (below) | 201, book | `not_signed_in`, `forbidden`, `invalid_request` |
| `POST /api/books/{id}/borrow` | yes | none | 200, book | `not_signed_in`, `book_not_found`, `book_unavailable`, `already_yours`, `loan_limit`, `invalid_request` |
| `POST /api/books/{id}/return` | yes | none | 200, book | `not_signed_in`, `book_not_found`, `not_borrowed_by_you`, `invalid_request` |
| `GET /api/my-books` | yes | none | 200, `{"books": [book, ...]}`, soonest due first | `not_signed_in` |

- `q` matches part of a title or author, ignoring case. `available=true` leaves out books on loan.
- `GET /api/books` sorts by title.

Session:

```json
{
  "token": "a-long-random-string",
  "user": { "username": "reader", "display_name": "Demo Reader", "role": "reader" }
}
```

`role` is `reader` or `librarian`.

New book. `title` and `author` are 1 to 200 characters, `description` is optional and at
most 2000. Surrounding spaces are removed, and unknown fields are refused.

```json
{ "title": "Gutters and How to Clear Them", "author": "Pim Quince", "description": "" }
```

## Test-only endpoint

`POST /test/reset` exists only when `BOOKNOOK_TEST_MODE=1`. Otherwise it is a 404.
It puts the seed data back and signs everyone out.

| Request body | Effect | Response |
| --- | --- | --- |
| none | The app uses the real date | 200, `{"today": "<today>"}` |
| `{"today": "2030-01-01"}` | The app behaves as if it is that day, until the next reset or restart | 200, `{"today": "2030-01-01"}` |

A bad body gives 422 in FastAPI's usual `{"detail": [...]}` shape.

## Seed data

Eight books. One, *The Night Bus to Elsewhere*, is on loan to `reader2` and 6 days
overdue on the day the data is seeded. Sign-ins are in the [README](../README.md).

## Pages

| Path | Page | Who |
| --- | --- | --- |
| `GET /` | List and search. Query: `q`, `available=true` | anyone |
| `GET /books/{id}` | One book | anyone |
| `GET /my-books` | Your books | signed in |
| `GET /books/new` | Add a book | librarian |
| `GET /sign-in` | Sign in (goes to `/` if already signed in) | anyone |
| `GET /privacy` | Privacy | anyone |

Forms post to `/sign-in`, `/sign-out`, `/books`, `/books/{id}/borrow` and
`/books/{id}/return`. Each carries a `csrf_token` field; a wrong or missing one gives
403 and changes nothing. A visitor who needs to sign in is sent to `/sign-in`.

After an action the address carries `?notice=borrowed`, `returned` or `added`, or
`?error=<code>` when the rules refused it.

## Accessible names

Find controls by role and name. No element needs a `data-testid`.

Playwright matches names loosely by default: `Books` also matches `My books` and
`Back to all books`. Use `{ exact: true }` when that matters.

| Where | Role | Name |
| --- | --- | --- |
| Every page | navigation | `Main` |
| Every page | link | `Skip to content`, `Book Nook`, `Books`, `Privacy` |
| Signed out | link | `Sign in` |
| Signed in | link | `My books` |
| Signed in | button | `Sign out` |
| Librarian | link | `Add a book` |
| After an action | status | `You borrowed this book.`, `You returned this book.`, `The book was added.` |
| After a refusal | alert | the error message |
| List | heading | `Books` |
| List | search | the search form (no name) |
| List | searchbox | `Search by title or author` |
| List | checkbox | `Available now` |
| List | button | `Search` |
| List | list | `Books`; each item has a heading with a link named by the title |
| Book | heading | the title |
| Book | button | `Borrow` or `Return` |
| Book, signed out | link | `Sign in` (a second one, inside the page) |
| Book | link | `Back to all books` |
| My books | heading | `My books` |
| My books | list | `My books` |
| My books | button | `Return <title>` |
| Add a book | heading | `Add a book` |
| Add a book | textbox | `Title`, `Author`, `Description (optional)` |
| Add a book | button | `Add book` |
| Sign in | heading | `Sign in` |
| Sign in | textbox | `Username` |
| Sign in | (password field) | label `Password` |
| Sign in | button | `Sign in` |

A book's state is shown as text: `Available`, `On loan`, or `Borrowed by you` with
`Due 16 March 2026`, plus `Overdue` when late.
