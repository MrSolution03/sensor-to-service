# Generate tests from the model instead of inventing them.
from collections import deque
T = {("BOOT","SELFTEST_OK"):"CONNECTING", ("BOOT","SELFTEST_FAIL"):"FAULT", ("CONNECTING","LINK_UP"):"ONLINE",
     ("CONNECTING","LINK_DOWN"):"OFFLINE", ("ONLINE","LINK_DOWN"):"OFFLINE", ("ONLINE","UPDATE_REQ"):"UPDATING",
     ("OFFLINE","RETRY"):"CONNECTING", ("FAULT","SENSOR_OK"):"CONNECTING", ("UPDATING","UPDATE_OK"):"BOOT",
     ("UPDATING","UPDATE_BAD"):"RECOVERY", ("RECOVERY","ROLLED_BACK"):"BOOT"}

def shortest_path(start, goal):
    """Breadth-first search: the shortest list of events from start to goal, or None."""
    return None  # TODO

for (state, event), target in T.items():
    path = shortest_path("BOOT", state)
    print("test:", path, "then", event, "must give", target)
