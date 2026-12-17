# Sensor to service

A hands-on course in IoT, embedded systems, networking and security for people who know Python.
Ten modules, one capstone (a secure environmental monitoring system), no hardware needed.

## Look at the site on your computer

```bash
python3 -m http.server 8000
```

Open http://localhost:8000. The site is plain HTML, CSS and JavaScript: no framework and no build server.

## Structure

```
index.html            the page
assets/style.css      design
assets/widgets.js     the 17 simulators
assets/app.js         lessons, progress, notebook, Python runner
assets/content.js     GENERATED from content/ and labs/
content/*.md          all lesson texts: edit here
labs/                 lab files, exercises with solutions, and the capstone system
labs.zip              GENERATED copy of labs/ for download
tools/build.py        builds the generated files (Python standard library only)
tools/check_site.py   browser test (needs: pip install playwright && playwright install chromium)
```

After a change in `content/` or `labs/`: `python3 tools/build.py`. The format is described at the top of that file.
The build stops if a lesson part is missing, an internal link is broken or a quiz has no single right answer.

## Test the labs

```bash
cd labs && python3 -m venv .venv && . .venv/bin/activate
pip install -r capstone/requirements.txt
python -m pytest -q test_exercises.py                              # 13 passed
cd capstone && make -C firmware test && python -m pytest -q        # 23 checks, 108 passed
```

The five system tests need `mosquitto` on the PATH and are skipped without it.

## Publish with GitHub Pages

1. Create a repository, for example `sensor-to-service`, and push this folder to the branch `main`.
2. On GitHub: **Settings → Pages → Deploy from a branch → main / (root) → Save**.

## Progress and privacy

Progress, notes and code are stored in the visitor's browser (`localStorage`, key `s2s.v1`). Nothing is sent to a server.
Fonts come from Google Fonts. The Python exercises load Pyodide from jsDelivr when somebody presses "Run and check".

## Decisions

| Decision | Reason | What we gave up |
|---|---|---|
| Static site, separate from the French `iot-lab` site | Same hosting as before; the old site stays untouched | No accounts, no progress on several devices |
| Lesson code is read from `labs/` | The code on the page is the code that was tested | A build step |
| Own small simulators | Work on a phone, each shows one idea and its limits | They are not general circuit solvers |
| Device talks to a gateway over serial | The same C code runs on a computer and on a board, without Wi-Fi passwords in firmware | Wi-Fi and TLS on the chip itself stay an extension |
| SQLite, one process | One file, easy to inspect, back up and restore | Not for large numbers of devices |
