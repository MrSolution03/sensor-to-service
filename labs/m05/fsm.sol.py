T = {
    ("BOOT", "SELFTEST_OK"): "CONNECTING",
    ("CONNECTING", "LINK_UP"): "ONLINE",
    ("ONLINE", "LINK_DOWN"): "OFFLINE",
    ("OFFLINE", "RETRY"): "CONNECTING",
    ("CONNECTING", "SENSOR_FAIL"): "FAULT",
    ("ONLINE", "SENSOR_FAIL"): "FAULT",
    ("OFFLINE", "SENSOR_FAIL"): "FAULT",
    ("FAULT", "SENSOR_OK"): "CONNECTING",
}

def step(state, event):
    nxt = T.get((state, event))
    return (state, False) if nxt is None else (nxt, True)

state = "BOOT"
for ev in ["SELFTEST_OK", "LINK_UP", "LINK_DOWN", "LINK_UP", "RETRY"]:
    state, ok = step(state, ev)
    print(f"{ev:12} -> {state}{'' if ok else '  (rejected)'}")
