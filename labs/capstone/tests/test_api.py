import sqlite3
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.store import Store


def test_api_needs_a_key_and_fails_closed(monkeypatch):
    s = Store(":memory:"); s.register("sim-01", "bench")
    with TestClient(create_app(s, consume=False)) as c:
        monkeypatch.delenv("API_KEY", raising=False)
        assert c.get("/api/devices", headers={"X-API-Key": ""}).status_code == 401
        monkeypatch.setenv("API_KEY", "k1")
        assert c.get("/api/devices").status_code == 401
        assert c.get("/api/devices", headers={"X-API-Key": "wrong"}).status_code == 401
        r = c.get("/api/devices", headers={"X-API-Key": "k1"})
        assert r.status_code == 200 and r.json()[0]["device_id"] == "sim-01"
        assert c.get("/api/devices/sim-01/readings?limit=9999", headers={"X-API-Key": "k1"}).status_code == 422


def test_backup_can_really_be_restored(tmp_path):
    s = Store(str(tmp_path / "a.db")); s.register("sim-01", "bench")
    s.add(dict(device_id="sim-01", boot_id=1, seq=1, ts="2026-01-01T00:00:00+00:00", temp_c=20, rh_pct=50))
    s.backup(str(tmp_path / "b.db"))
    assert Store(str(tmp_path / "b.db")).counts()["readings"] == 1
    assert s.purge(days=30) == 1 and s.counts()["readings"] == 0
