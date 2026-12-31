# Test It For Real: Book Nook

Book Nook is a small neighbourhood book-lending app: sign in, search, borrow, return. It is
the demo project for the Agent 7 video series on software testing. Clone it and write tests
against it.

It is for your own computer only. Its passwords are fakes, printed below.

## What you need

- [Docker](https://docs.docker.com/get-docker/) with Compose (Docker Desktop is fine)
- [Node.js](https://nodejs.org/) 22 or later, for the browser test
- Python 3.12 or later, for the Python tests and for running the app outside Docker
- [Git](https://git-scm.com/downloads), to clone this repository

**Mac:** check `python3 --version` first. The `python3` that comes with Apple's developer
tools is 3.9, which is too old. Install a newer one from
[python.org](https://www.python.org/downloads/) and open a new terminal.

**Linux:** what a fresh Ubuntu or Debian can lack, even with the tools above installed
(`libatomic1` is for Node.js):

```sh
sudo apt install python3-venv libatomic1
sudo usermod -aG docker $USER    # use Docker without sudo; then log out and back in
```

**Windows:** use Docker Desktop, and type the commands in PowerShell or in WSL.

## Start

```sh
git clone https://github.com/jacobbennyjohn/test-it-for-real.git
cd test-it-for-real
docker compose up -d --build --wait
```

Open <http://localhost:8080>.

| Username | Demo password (fake) | Who |
| --- | --- | --- |
| `reader` | `demo-reader-password` | a reader with no books |
| `reader2` | `demo-reader2-password` | a reader with one overdue book |
| `librarian` | `demo-librarian-password` | can add books |

## Run the tests

Python tests. Docker must be running: they start their own throwaway database.

```sh
python3 -m venv .venv
source .venv/bin/activate        # PowerShell: py -m venv .venv ; .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest
ruff check .
```

With Colima instead of Docker Desktop, `pytest` stops with "error while creating mount
source path". Run `export TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock` first.

Browser smoke test, with the site started:

```sh
cd e2e
npm ci
npx playwright install chromium  # on Linux or WSL add --with-deps
npm test
cd ..
```

## Test mode

This adds `POST /test/reset`, which puts the seed data back and can set the date.
See [the contract](docs/CONTRACT.md#test-only-endpoint).

```sh
docker compose -f compose.yaml -f compose.test.yaml up -d --build --wait
curl -X POST http://localhost:8080/test/reset     # PowerShell: curl.exe
```

## Run the app outside Docker

The database still comes from Compose, on port 54329.

```sh
docker compose stop web          # frees port 8080
docker compose up -d --wait db
pip install -r requirements.txt  # in the virtual environment from above
uvicorn booknook.main:create_app --factory --port 8080 --reload
```

To use a PostgreSQL 17 of your own, set `BOOKNOOK_DATABASE_URL`. The app creates its
tables and seed data in an empty database.

If port 54329 is taken, set `BOOKNOOK_DB_PORT` for Compose and put the same port in
`BOOKNOOK_DATABASE_URL`.

## Stop and clean up

```sh
docker compose down       # stop, keep the data
docker compose down -v    # stop and erase the data
```

## More

- [Contract](docs/CONTRACT.md): pages, API, and the names of the controls
- [Planted bugs](docs/BUGS.md): switch on a bug and catch it (spoilers)
- [Exercises](qa/README.md): one for each episode
