def matches(filt, topic):
    f, t = filt.split("/"), topic.split("/")
    for i, part in enumerate(f):
        if part == "#":
            return True
        if i >= len(t) or (part != "+" and part != t[i]):
            return False
    return len(f) == len(t)

ACL = {"device": ["v1/devices/%u/telemetry", "v1/devices/%u/status"], "backend": []}

def may_publish(role, user, topic):
    # A user called "+" or "#" would turn into a wildcard, so refuse such names.
    if not user or any(c in user for c in "+#/"):
        return False
    return any(matches(f.replace("%u", user), topic) for f in ACL[role])

print(matches("v1/devices/+/telemetry", "v1/devices/sim-01/telemetry"))
print(may_publish("device", "sim-01", "v1/devices/sim-02/telemetry"))
