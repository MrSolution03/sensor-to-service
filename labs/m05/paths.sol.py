from collections import deque
T = {("BOOT","SELFTEST_OK"):"CONNECTING", ("BOOT","SELFTEST_FAIL"):"FAULT", ("CONNECTING","LINK_UP"):"ONLINE",
     ("CONNECTING","LINK_DOWN"):"OFFLINE", ("ONLINE","LINK_DOWN"):"OFFLINE", ("ONLINE","UPDATE_REQ"):"UPDATING",
     ("OFFLINE","RETRY"):"CONNECTING", ("FAULT","SENSOR_OK"):"CONNECTING", ("UPDATING","UPDATE_OK"):"BOOT",
     ("UPDATING","UPDATE_BAD"):"RECOVERY", ("RECOVERY","ROLLED_BACK"):"BOOT"}

def shortest_path(start, goal):
    paths, todo = {start: []}, deque([start])
    while todo:
        s = todo.popleft()
        if s == goal:
            return paths[s]
        for (a, e), b in T.items():
            if a == s and b not in paths:
                paths[b] = paths[s] + [e]
                todo.append(b)
    return None

for (state, event), target in T.items():
    path = shortest_path("BOOT", state)
    print("test:", path, "then", event, "must give", target)
