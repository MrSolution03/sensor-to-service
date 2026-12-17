"""The message contract: what the gateway produces, the backend must accept."""
import json
from datetime import datetime, timezone

import pytest
from backend.app import handle
from backend.store import Store
from backend.validate import Invalid, validate
from gateway import decode, encode, to_message

NOW = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
TOPIC = "v1/devices/sim-01/telemetry"


def good(**change):
    _, m = to_message("T,7,3,1500,2345,5510", "sim-01", NOW)
    return json.dumps(m | change).encode()


def test_gateway_output_is_accepted_and_time_is_corrected():
    m = validate(TOPIC, good(), NOW)
    assert m["temp_c"] == 23.45 and m["ts"].startswith("2026-01-15T11:59:58.500")


def test_frames():
    assert decode(encode("A,12")) == "A,12"
    assert decode(encode("A,12").replace("2", "3", 1)) is None
    assert to_message("T,7,x,0,1,1", "sim-01", NOW) is None


@pytest.mark.parametrize("bad", [
    {"temp_c": 999}, {"temp_c": "23"}, {"temp_c": True}, {"temp_c": float("nan")}, {"rh_pct": -1},
    {"seq": 0}, {"seq": 1.5}, {"schema": 2}, {"device_id": "other"}, {"extra": 1},
    {"ts": "yesterday"}, {"ts": "2026-01-15T12:00:00"}, {"ts": "2027-01-01T00:00:00Z"}])
def test_bad_fields_are_rejected(bad):
    with pytest.raises(Invalid):
        validate(TOPIC, good(**bad), NOW)


@pytest.mark.parametrize("raw", [b"", b"{", b"[]", b"null", b"\xff\xfe", b"9" * 2000, b"[" * 1000])
def test_garbage_is_rejected(raw):
    with pytest.raises(Invalid):
        validate(TOPIC, raw, NOW)


def test_handle_duplicate_unknown_and_disabled():
    s = Store(":memory:")
    assert handle(s, TOPIC, good()) == "rejected"          # not registered
    s.register("sim-01", "bench")
    assert handle(s, TOPIC, good()) == "stored"
    assert handle(s, TOPIC, good()) == "duplicate"         # QoS 1 sent it twice
    s.set_enabled("sim-01", False)
    assert handle(s, TOPIC, good(seq=4)) == "rejected"     # decommissioned
    assert s.counts() == {"readings": 1, "rejects": 2}
