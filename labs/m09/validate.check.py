def _try(p, t="v1/devices/sim-01/telemetry"):
    try: return check(t, p)
    except Exception as e: raise AssertionError(f"check() crashed with {type(e).__name__} on {p!r}. One bad message must not stop the service.") from None
assert _try('{"device_id":"sim-01","seq":1,"temp_c":-40}') == "ok", "-40 is allowed"
for bad, why in [("{", "broken JSON"), ("[]", "a list"), ("null", "null"), ('{"seq":1,"temp_c":1}', "missing device_id"),
    ('{"device_id":"sim-02","seq":1,"temp_c":1}', "device_id differs from the topic"),
    ('{"device_id":"sim-01","seq":0,"temp_c":1}', "seq 0"), ('{"device_id":"sim-01","seq":true,"temp_c":1}', "seq true"),
    ('{"device_id":"sim-01","seq":1,"temp_c":"23"}', "temperature as text"), ('{"device_id":"sim-01","seq":1,"temp_c":-41}', "-41 C"),
    ('{"device_id":"sim-01","seq":1,"temp_c":NaN}', "NaN (every comparison with NaN is False)"),
    ('{"device_id":"sim-01","seq":1,"temp_c":1,"admin":1}', "an extra field")]:
    assert _try(bad) != "ok", f"You accepted {why}"
assert _try('{"device_id":"x","seq":1,"temp_c":1}', "x") != "ok", "You accepted a wrong topic"
