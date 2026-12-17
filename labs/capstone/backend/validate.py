"""Everything that arrives from the network is untrusted until it passes here."""
import json
from datetime import datetime, timedelta, timezone

FIELDS = {"schema", "device_id", "boot_id", "seq", "ts", "temp_c", "rh_pct"}
MAX_FUTURE = timedelta(minutes=5)


class Invalid(ValueError):
    pass


def _number(m, key, low, high):
    v = m[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not low <= v <= high:
        raise Invalid(f"{key} out of range or not a number")
    return v


def validate(topic: str, payload: bytes, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    parts = topic.split("/")
    if len(parts) != 4 or parts[:2] != ["v1", "devices"] or parts[3] != "telemetry":
        raise Invalid("unexpected topic")
    if len(payload) > 1024:
        raise Invalid("payload too large")
    try:
        m = json.loads(payload)
    except (ValueError, RecursionError):
        raise Invalid("not JSON") from None
    if not isinstance(m, dict) or set(m) != FIELDS:
        raise Invalid("wrong fields")
    if m["schema"] != 1:
        raise Invalid("unknown schema version")
    # The broker checked WHO wrote to this topic. The payload must agree with it.
    if m["device_id"] != parts[2]:
        raise Invalid("device_id does not match topic")
    for k in ("boot_id", "seq"):
        if not isinstance(m[k], int) or isinstance(m[k], bool) or not 1 <= m[k] < 2**32:
            raise Invalid(f"bad {k}")
    _number(m, "temp_c", -40, 85)          # the sensor's own working range
    _number(m, "rh_pct", 0, 100)
    try:
        ts = datetime.fromisoformat(m["ts"])
    except (TypeError, ValueError):
        raise Invalid("bad ts") from None
    if ts.tzinfo is None:
        raise Invalid("ts has no time zone")
    if ts > now + MAX_FUTURE:
        raise Invalid("ts is in the future")
    return m | {"ts": ts.astimezone(timezone.utc).isoformat(timespec="milliseconds")}
