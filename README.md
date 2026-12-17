# Sensor to service

A hands-on course in IoT, embedded systems, networking and security for people who know Python.
Ten modules, one capstone (a secure environmental monitoring system), no hardware needed.

## Look at the site on your computer

```bash
python3 -m http.server 8000
```

Open http://localhost:8000. The site is plain HTML, CSS and JavaScript: no framework and no build server.

## Put it on your server with Docker

```bash
cp .env.example .env      # set the two passwords
docker compose up -d --build
```

Open http://localhost:8010 and create an account: progress is then saved in PostgreSQL.
The complete way to a public server with Nginx and HTTPS is in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

```
visitor -> Nginx of the server (HTTPS) -> web (Nginx: the site) -> api x 2 (FastAPI) -> db (PostgreSQL, volume)
```

The API keeps nothing in memory, so `API_COPIES` in `.env` sets how many copies share the work.

## Structure

```
index.html            the page
assets/style.css      design
assets/widgets.js     the 17 simulators
assets/app.js         lessons, progress, notebook, Python runner
assets/content.js     GENERATED from content/ and labs/
content/*.md          all lesson texts: edit here
labs/                 lab files, exercises with solutions, and the capstone system
server/               accounts and progress API: app, migrations, tests
Dockerfile, compose.yml, deploy/, scripts/   containers, Nginx, backup, restore, update
labs.zip              GENERATED copy of labs/ for download
tools/build.py        builds the generated files (Python standard library only)
tests/check_accounts.py   browser test of saving on the server
tools/check_site.py   browser test (needs: pip install playwright && playwright install chromium)
```

After a change in `content/` or `labs/`: `python3 tools/build.py`. The format is described at the top of that file.
The build stops if a lesson part is missing, an internal link is broken or a quiz has no single right answer.

## Test the labs

```bash
cd labs && python3 -m venv .venv && . .venv/bin/activate
pip install -r capstone/requirements.txt
python -m pytest -q test_exercises.py                              # 13 passed
cd capstone && make -C firmware test && python -m pytest -q        # 23 checks, 109 passed
```

The six system tests need `mosquitto` on the PATH and are skipped without it.

## Test the server

```bash
cd server && python3 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.lock && pip install pytest httpx2
export TEST_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/course_test   # it is emptied
PYTHONPATH=. python -m pytest -q                                   # 24 passed
```

GitHub Actions runs all tests and starts the real containers after each push.

## Publish with GitHub Pages (without accounts)

1. Create a repository, for example `sensor-to-service`, and push this folder to the branch `main`.
2. On GitHub: **Settings → Pages → Deploy from a branch → main / (root) → Save**.

## Progress and privacy

Progress, notes and code are always stored in the visitor's browser (`localStorage`, key `s2s.v1`).
On a site with the API, signed-in visitors also have them in PostgreSQL. The server stores email, name, an Argon2 hash of the password and the progress. People can download or delete everything on their account page.
Fonts come from Google Fonts. With Docker, Pyodide comes from your own server; otherwise from jsDelivr, when somebody presses "Run and check".

## Decisions

| Decision | Reason | What we gave up |
|---|---|---|
| The site works with and without the API | GitHub Pages stays possible; a server failure does not stop learning | Two ways to save must be tested |
| Progress is stored in small pieces | Two devices do not overwrite each other | If both change the same note offline, the later one wins |
| Sessions and limits in PostgreSQL | Any API copy can answer any request | One more small query per request |
| Lesson code is read from `labs/` | The code on the page is the code that was tested | A build step |
| Own small simulators | Work on a phone, each shows one idea and its limits | They are not general circuit solvers |
| Device talks to a gateway over serial | The same C code runs on a computer and on a board, without Wi-Fi passwords in firmware | Wi-Fi and TLS on the chip itself stay an extension |
| SQLite, one process | One file, easy to inspect, back up and restore | Not for large numbers of devices |
