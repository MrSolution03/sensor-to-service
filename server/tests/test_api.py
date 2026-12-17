import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings, get_settings
from app.db import get_engine

ANA = {"email": "ana@example.com", "password": "long password ana"}


def put(c, *items):
    return c.patch(
        "/api/progress", json={"items": [{"kind": k, "key": i, "value": v} for k, i, v in items]}
    )


def got(c):
    return {(i["kind"], i["key"]): i["value"] for i in c.get("/api/progress").json()["items"]}


def test_progress_is_saved_changed_and_deleted(sign_up):
    ana = sign_up("ana")
    entry = {"id": "1-a", "l": "m1-1", "w": "current", "v": "3.94 mA", "e": "s", "t": 1}
    assert (
        put(
            ana,
            ("done", "m1-1", 123),
            ("notes", "m1-1", "héllo"),
            ("code", "m01/accept", "x = 1"),
            ("quiz", "m1-1", {"0": 2}),
            ("log", "1-a", entry),
            ("meta", "last", "m1-1"),
        ).status_code
        == 204
    )
    assert len(got(ana)) == 6 and got(ana)["log", "1-a"] == entry
    assert put(ana, ("notes", "m1-1", "new"), ("done", "m1-1", None)).status_code == 204
    assert got(ana)["notes", "m1-1"] == "new" and ("done", "m1-1") not in got(ana)


def test_a_session_works_on_every_copy_of_the_api(sign_up, apps):
    ana = sign_up("ana", app=0)
    put(ana, ("done", "m1-1", 1))
    other = TestClient(apps[1], cookies=dict(ana.cookies))
    assert got(other) == {("done", "m1-1"): 1}


def test_people_cannot_see_or_change_each_other(sign_up, client):
    ana, ben = sign_up("ana"), sign_up("ben")
    put(ana, ("notes", "m1-1", "private"))
    put(ben, ("notes", "m1-1", None))
    assert got(ben) == {} and got(ana) == {("notes", "m1-1"): "private"}
    assert (
        client.get("/api/progress").status_code == put(client, ("done", "a", 1)).status_code == 401
    )


@pytest.mark.parametrize(
    "item",
    [
        {"kind": "admin", "key": "a", "value": 1},
        {"kind": "done", "key": "a b", "value": 1},
        {"kind": "done", "key": "a", "value": "x"},
        {"kind": "done", "key": "a", "value": True},
        {"kind": "notes", "key": "a", "value": "x" * 20_001},
        {"kind": "notes", "key": "a", "value": "a\u0000b"},
        {"kind": "quiz", "key": "a", "value": {"x": 1}},
        {"kind": "log", "key": "a", "value": {"w": "x"}},
        {"kind": "done", "key": "a", "value": 1, "user_id": "x"},
    ],
)
def test_bad_items_are_refused_and_nothing_is_saved(sign_up, item):
    ana = sign_up("ana")
    r = ana.patch(
        "/api/progress", json={"items": [{"kind": "done", "key": "ok", "value": 1}, item]}
    )
    assert r.status_code == 422 and got(ana) == {}


def test_limits_on_size(sign_up, monkeypatch):
    ana = sign_up("ana")
    r = ana.patch(
        "/api/progress", content=b"x" * 600_000, headers={"content-type": "application/json"}
    )
    assert r.status_code == 413
    monkeypatch.setattr(get_settings(), "max_items_per_user", 2)
    assert put(ana, *[("done", f"m{i}", i) for i in range(3)]).status_code == 413 and got(ana) == {}


def test_two_devices_at_once(sign_up, apps):
    ana = sign_up("ana")
    errors = []

    def work(n):
        c = TestClient(apps[n % 2], cookies=dict(ana.cookies))
        for i in range(10):
            keys = range(20) if n % 2 else reversed(range(20))
            r = put(c, *[("notes", f"k{k}", f"{n}-{i}") for k in keys])
            if r.status_code != 204:
                errors.append(r.text)

    threads = [threading.Thread(target=work, args=(n,)) for n in range(6)]
    [t.start() for t in threads], [t.join() for t in threads]
    assert not errors and len(got(ana)) == 20


def test_sign_in_rules(sign_up, client):
    sign_up("ana")
    wrong = client.post("/api/auth/login", json=ANA | {"password": "no"})
    unknown = client.post("/api/auth/login", json={"email": "x@example.com", "password": "no"})
    assert (
        wrong.status_code == unknown.status_code == 401
        and wrong.json()["detail"] == unknown.json()["detail"]
    )
    assert (
        client.post("/api/auth/login", json=ANA | {"email": "ANA@example.com"}).status_code == 200
    )
    again = client.post("/api/auth/register", json=ANA | {"display_name": "x"})
    assert again.status_code == 409
    short = client.post(
        "/api/auth/register",
        json={"email": "c@example.com", "display_name": "c", "password": "secret-1"},
    )
    assert short.status_code == 422 and "secret-1" not in short.text


def test_the_limit_counts_across_copies_and_survives_a_rollback(sign_up, apps):
    sign_up("ana")
    codes = [
        TestClient(apps[i % 2]).post("/api/auth/login", json=ANA | {"password": "no"}).status_code
        for i in range(12)
    ]
    assert codes == [401] * 10 + [429] * 2


def test_secrets_are_not_stored_in_clear(sign_up):
    ana = sign_up("ana")
    with get_engine().connect() as c:
        h, t = c.execute(
            text("SELECT password_hash, token_hash FROM users JOIN auth_sessions ON user_id = id")
        ).one()
    assert h.startswith("$argon2id$") and t != ana.cookies["s2s_session"]


def test_cookie_is_secure_in_production(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "environment", "production")
    c = (
        client.post("/api/auth/register", json=ANA | {"display_name": "a"})
        .headers["set-cookie"]
        .lower()
    )
    assert all(x in c for x in ("httponly", "secure", "samesite=lax"))


def test_other_sites_are_refused(sign_up):
    r = sign_up("ana").patch(
        "/api/progress", json={"items": []}, headers={"origin": "https://other.example"}
    )
    assert r.status_code == 403


def test_password_change_signs_out_other_devices(sign_up, client):
    ana = sign_up("ana")
    client.post("/api/auth/login", json=ANA)
    new = {"current_password": ANA["password"], "new_password": "a completely new one"}
    assert ana.post("/api/auth/password", json=new | {"current_password": "no"}).status_code == 403
    assert ana.post("/api/auth/password", json=new).status_code == 204
    assert (
        ana.get("/api/auth/me").status_code == 200 and client.get("/api/auth/me").status_code == 401
    )


def test_sign_out_and_delete(sign_up):
    ana = sign_up("ana")
    old = dict(ana.cookies)
    put(ana, ("done", "m1-1", 1))
    assert ana.get("/api/auth/export").json()["items"][0]["key"] == "m1-1"
    assert ana.post("/api/auth/delete", json={"password": "no"}).status_code == 403
    assert ana.post("/api/auth/delete", json={"password": ANA["password"]}).status_code == 204
    with get_engine().connect() as c:
        assert (
            c.execute(
                text("SELECT (SELECT count(*) FROM users) + (SELECT count(*) FROM progress_items)")
            ).scalar()
            == 0
        )
    ana.cookies.update(old)
    assert ana.get("/api/auth/me").status_code == 401


def test_closed_registration(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "allow_registration", False)
    assert client.post("/api/auth/register", json=ANA | {"display_name": "a"}).status_code == 403
    assert client.get("/api/config").json()["registration"] is False


@pytest.mark.parametrize(
    "bad",
    [
        {"database_url": "postgresql://a:change-me@db/x", "allowed_hosts": "a.example"},
        {"database_url": "postgresql://a:ok@db/x", "allowed_hosts": "*"},
    ],
)
def test_production_refuses_example_settings(bad):
    with pytest.raises(ValueError):
        Settings(environment="production", **bad)
