import sqlite3, threading
from datetime import datetime, timedelta, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices(
  device_id TEXT PRIMARY KEY, label TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
  online INTEGER NOT NULL DEFAULT 0, last_seen TEXT);
CREATE TABLE IF NOT EXISTS readings(
  device_id TEXT NOT NULL REFERENCES devices(device_id),
  boot_id INTEGER NOT NULL, seq INTEGER NOT NULL,
  ts TEXT NOT NULL,            -- when it was measured (UTC)
  received_at TEXT NOT NULL,   -- when it reached us (UTC)
  temp_c REAL NOT NULL, rh_pct REAL NOT NULL,
  PRIMARY KEY(device_id, boot_id, seq));
CREATE INDEX IF NOT EXISTS by_time ON readings(device_id, ts);
CREATE TABLE IF NOT EXISTS rejects(at TEXT NOT NULL, topic TEXT NOT NULL, reason TEXT NOT NULL);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Store:
    def __init__(self, path="readings.db"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)

    def _write(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args).rowcount

    def _read(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args)]

    def register(self, device_id, label):
        self._write("INSERT INTO devices(device_id,label) VALUES(?,?) "
                    "ON CONFLICT(device_id) DO UPDATE SET label=excluded.label", (device_id, label))

    def set_enabled(self, device_id, enabled):
        self._write("UPDATE devices SET enabled=? WHERE device_id=?", (int(enabled), device_id))

    def is_enabled(self, device_id):
        r = self._read("SELECT enabled FROM devices WHERE device_id=?", (device_id,))
        return bool(r and r[0]["enabled"])

    def add(self, m) -> bool:
        """True if new, False if we already had it (QoS 1 may deliver twice)."""
        now = utcnow()
        n = self._write("INSERT OR IGNORE INTO readings VALUES(?,?,?,?,?,?,?)",
                        (m["device_id"], m["boot_id"], m["seq"], m["ts"], now, m["temp_c"], m["rh_pct"]))
        self._write("UPDATE devices SET last_seen=? WHERE device_id=?", (now, m["device_id"]))
        return n == 1

    def reject(self, topic, reason):
        self._write("INSERT INTO rejects VALUES(?,?,?)", (utcnow(), topic[:200], reason))

    def set_online(self, device_id, online):
        self._write("UPDATE devices SET online=? WHERE device_id=?", (int(online), device_id))

    def devices(self):
        return self._read("SELECT * FROM devices ORDER BY device_id")

    def readings(self, device_id, limit=100):
        return self._read("SELECT * FROM readings WHERE device_id=? ORDER BY ts DESC LIMIT ?",
                          (device_id, limit))

    def counts(self):
        return {t: self._read(f"SELECT COUNT(*) n FROM {t}")[0]["n"] for t in ("readings", "rejects")}

    def purge(self, days=30):
        cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="milliseconds")
        return self._write("DELETE FROM readings WHERE ts < ?", (cut,))

    def backup(self, path):
        with self.lock, sqlite3.connect(path) as out:
            self.db.backup(out)
        out.close()
