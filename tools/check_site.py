#!/usr/bin/env python3
"""Opens every page in a real browser and reports problems. Usage: tools/check_site.py [screenshot-folder]"""
import functools, http.server, json, re, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
course = json.loads((ROOT / "assets/content.js").read_text().split("window.COURSE = ", 1)[1].rstrip(";\n"))
ids = ["map"] + [l["id"] for m in course["modules"] for l in m["lessons"]] + ["tools", "hardware", "about", "notebook"]
problems = []

with sync_playwright() as p:
    b = p.chromium.launch()
    for width, theme in ((1280, "light"), (390, "dark")):
        pg = b.new_page(viewport={"width": width, "height": 850}, color_scheme=theme)
        pg.route(re.compile(r"^https://"), lambda r: r.abort())
        pg.on("pageerror", lambda e: problems.append(f"{pg.url} script error: {e}"))
        for i in ids:
            pg.goto(URL + "#" + i); pg.wait_for_timeout(120)
            over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            if over > 0: problems.append(f"{i} at {width}px: {over}px too wide")
            bad = pg.evaluate("""() => [...document.querySelectorAll('main button, main a, main input, main select, main textarea')]
              .filter(e => !(e.textContent || e.getAttribute('aria-label') || (e.labels && e.labels[0] && e.labels[0].textContent) || '').trim()).map(e => e.outerHTML.slice(0, 90))""")
            problems += [f"{i}: control without a name {x}" for x in bad]
            lit = pg.evaluate("() => (document.querySelector('main').innerText.match(/\\*\\*|\\[\\[|undefined (?!behaviour|reference|symbols|memory)/gi) || []).join(' ')")
            if lit: problems.append(f"{i}: suspicious text {lit}")
            dup = pg.evaluate("() => { const s = {}; document.querySelectorAll('[id]').forEach(e => s[e.id] = (s[e.id] || 0) + 1); return Object.keys(s).filter(k => s[k] > 1) }")
            if dup: problems.append(f"{i}: id used twice {dup}")
        # press every button and change every control in every simulator
        for i in ids:
            pg.goto(URL + "#" + i); pg.wait_for_timeout(60)
            for k in range(pg.locator("[data-w]").count()):
                w = pg.locator("[data-w]").nth(k)
                for s in range(w.locator("select").count()):
                    for v in w.locator("select").nth(s).locator("option").evaluate_all("o => o.map(x => x.value)"):
                        if w.locator("select").nth(s).is_visible(): w.locator("select").nth(s).select_option(v)
                w.evaluate("""h => { h.querySelectorAll('input[type=range]').forEach(r => { for (const v of [r.min, r.max]) { r.value = v; r.dispatchEvent(new Event('input')); } });
                  h.querySelectorAll('input[type=checkbox]').forEach(c => c.click()); [...h.querySelectorAll('.ctl button')].forEach(x => x.click()); [...h.querySelectorAll('.ctl button')].forEach(x => x.click()); }""")
                txt = w.inner_text()
                if re.search(r"NaN|undefined|Infinity", txt): problems.append(f"{i} simulator {k}: {re.search(r'.*(NaN|undefined|Infinity).*', txt)[0][:90]}")
                w.locator(".rs").click()
        if SHOTS:
            SHOTS.mkdir(exist_ok=True)
            for i in ("map", "m2-1", "m5-1", "m7-2", "m4-6", "hardware"):
                pg.goto(URL + "#" + i); pg.wait_for_timeout(2600 if i == "map" else 400)
                if i == "map": pg.evaluate("scrollTo(0,0)")
                pg.screenshot(path=SHOTS / f"{i}-{width}.png", full_page=(i == "m2-1"))
        pg.close()
    # progress survives a reload
    pg = b.new_page(); pg.route(re.compile(r"^https://"), lambda r: r.abort()); pg.goto(URL + "#m1-1")
    pg.locator("#done").click(); pg.fill("#notes", "hello <b>x</b>"); pg.fill("#nw", "<img src=x onerror=alert(1)>"); pg.fill("#nv", "3 mA"); pg.locator("#nbf button").click()
    pg.locator(".q input").first.click(); pg.reload()
    if pg.locator("#done").get_attribute("aria-pressed") != "true": problems.append("progress lost after reload")
    if pg.input_value("#notes") != "hello <b>x</b>": problems.append("notes lost after reload")
    pg.goto(URL + "#notebook")
    if pg.locator("#all img").count(): problems.append("notebook renders markup")
    if "3 mA" not in pg.inner_text("#all"): problems.append("notebook entry missing")
    b.close()
print("\n".join(problems) or f"ok: {len(ids)} pages at two widths, every simulator control pressed, progress kept")
sys.exit(bool(problems))
