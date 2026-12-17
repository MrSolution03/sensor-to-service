#!/usr/bin/env python3
"""Browser test of saving progress on the server.  Usage: tests/check_accounts.py http://localhost:8010
Creates two throw-away accounts and deletes them at the end."""
import sys, time
from playwright.sync_api import sync_playwright

URL = sys.argv[1].rstrip("/") + "/"
A, B, PW = f"t{time.time_ns()}@example.com", f"u{time.time_ns()}@example.com", "a long test password"
SAVED = "Saved to your account"


def synced(p): p.wait_for_function("t => document.getElementById('sync').textContent === t", arg=SAVED, timeout=15000)
def sign(p, form, email, name=None):
    # each form has its own page, and a link leads to the other one
    p.goto(URL + ("#signin" if form == "up" else "#register"))
    p.get_by_text("Create an account" if form == "up" else "Sign in", exact=True).last.click()
    p.wait_for_selector(f"#{form}"); assert p.locator("form").count() == 1
    p.fill(f"#{form}-email", email); p.fill(f"#{form}-password", PW)
    if name: p.fill(f"#{form}-display_name", name)
    p.click(f"#{form} button"); p.wait_for_selector("#map"); synced(p)
def note(p, l): p.goto(URL + "#" + l); return p.input_value("#notes")


with sync_playwright() as pw:
    b = pw.chromium.launch()
    errors = []
    def device():
        c = b.new_context(); p = c.new_page()
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: errors.append(m.text) if "Content Security Policy" in m.text and "fonts.g" not in m.text else None)
        return c, p
    c1, p1 = device(); c2, p2 = device()

    # work before the account exists is not lost
    p1.goto(URL + "#m1-1"); p1.fill("#notes", "before the account"); p1.click("#done")
    sign(p1, "up", A, "Tester")
    p1.goto(URL + "#m2-1"); p1.fill("#nw", "LED current"); p1.fill("#nv", "3.94 mA"); p1.click("#nbf button")
    p1.locator(".q input").nth(1).click(); p1.fill(".ed", "print('draft')"); synced(p1)

    # a second device sees everything
    sign(p2, "in", A)
    assert note(p2, "m1-1") == "before the account"
    p2.goto(URL + "#m2-1"); assert "3.94 mA" in p2.inner_text("#nbl") and p2.input_value(".ed") == "print('draft')"
    assert p2.locator(".q input").nth(1).is_checked()

    # both devices change different things; neither overwrites the other
    p1.goto(URL + "#m1-2"); p1.fill("#notes", "from one"); p2.goto(URL + "#m2-2"); p2.fill("#notes", "from two"); synced(p1); synced(p2)
    p1.reload(); synced(p1); assert note(p1, "m2-2") == "from two" and note(p1, "m1-2") == "from one"

    # no connection: work is kept and sent later, also after closing the page
    c1.route("**/api/**", lambda r: r.abort()); p1.goto(URL + "#m1-2"); p1.fill("#notes", "offline work"); p1.wait_for_timeout(1800)
    assert "sent later" in p1.inner_text("#sync")
    p1.close(); c1.unroute("**/api/**"); p1 = c1.new_page(); p1.goto(URL + "#m1-2"); synced(p1)
    p2.reload(); synced(p2); assert note(p2, "m1-2") == "offline work"

    # clearing a note clears it everywhere
    p1.fill("#notes", ""); synced(p1); p1.wait_for_timeout(1500); p2.reload(); synced(p2); assert note(p2, "m1-2") == ""

    # sign out leaves nothing for the next person on this computer
    p1.goto(URL + "#account"); p1.get_by_text("Sign out", exact=True).click(); p1.wait_for_selector("#map")
    assert note(p1, "m1-1") == ""
    sign(p1, "up", B, "Other"); assert note(p1, "m1-1") == ""

    # Python runs under the server's security rules, from the server's own files
    hosts = []; p2.on("request", lambda r: hosts.append(r.url))
    p2.goto(URL + "#m3-1"); p2.get_by_text("Run and check").click()
    p2.wait_for_function("() => [...document.querySelectorAll('.fb')].some(e => e.textContent.startsWith('Not yet'))", timeout=60000)
    assert any("/vendor/pyodide/" in u for u in hosts) and not any("jsdelivr" in u for u in hosts)

    for p in (p1, p2):
        p.goto(URL + "#account"); p.fill("#del-password", PW); p.click("#del button"); p.get_by_text("cannot be undone").wait_for(); p.click("#del button"); p.wait_for_selector("#map")
    p2.goto(URL + "#signin"); p2.fill("#in-email", A); p2.fill("#in-password", PW); p2.click("#in button"); p2.get_by_text("not correct").wait_for()
    b.close()
assert not errors, errors
print("ok: saved, seen on a second device, joined, kept offline, separated between people, deleted")
