assert T.get(("OFFLINE", "RETRY")) == "CONNECTING", "TODO 1 is missing"
for s in ("CONNECTING", "ONLINE", "OFFLINE"):
    assert T.get((s, "SENSOR_FAIL")) == "FAULT", f"TODO 2 is missing for {s}"
assert T.get(("FAULT", "SENSOR_OK")) == "CONNECTING", "TODO 3: the link may have died while we were in FAULT"
assert step("BOOT", "LINK_UP") == ("BOOT", False), "TODO 4: return the same state and False"
