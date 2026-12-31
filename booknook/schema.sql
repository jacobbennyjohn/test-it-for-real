CREATE TABLE IF NOT EXISTS users (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      text NOT NULL UNIQUE,
    display_name  text NOT NULL,
    password_hash text NOT NULL,
    role          text NOT NULL CHECK (role IN ('reader', 'librarian'))
);

-- A book has one borrower_id column, so it cannot have two borrowers.
-- The three borrowing columns are either all empty or all filled in.
CREATE TABLE IF NOT EXISTS books (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title       text NOT NULL,
    author      text NOT NULL,
    description text NOT NULL DEFAULT '',
    borrower_id integer REFERENCES users (id),
    borrowed_on date,
    due_on      date,
    CHECK (num_nulls(borrower_id, borrowed_on, due_on) IN (0, 3))
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash text PRIMARY KEY,
    user_id    integer NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    kind       text NOT NULL CHECK (kind IN ('web', 'api')),
    csrf_token text NOT NULL
);
