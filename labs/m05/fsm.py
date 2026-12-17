# The state machine as DATA: (state, event) -> next state.
T = {
    ("BOOT", "SELFTEST_OK"): "CONNECTING",
    ("CONNECTING", "LINK_UP"): "ONLINE",
    ("ONLINE", "LINK_DOWN"): "OFFLINE",
    # TODO 1: after OFFLINE, a RETRY goes back to CONNECTING
    # TODO 2: a SENSOR_FAIL in CONNECTING, ONLINE or OFFLINE goes to FAULT
    # TODO 3: from FAULT, SENSOR_OK goes to CONNECTING (not straight to ONLINE!)
}

def step(state, event):
    """Return (next_state, accepted). A forbidden event must change nothing."""
    return T[(state, event)], True  # TODO 4: this crashes on a forbidden event

state = "BOOT"
for ev in ["SELFTEST_OK", "LINK_UP", "LINK_DOWN"]:
    state, ok = step(state, ev)
    print(f"{ev:12} -> {state}")
