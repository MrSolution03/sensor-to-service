# Write the rule a broker uses to decide: may this client publish to this topic?
# In a filter, + matches exactly one level and # matches everything from there on.
def matches(filt, topic):
    return filt == topic  # TODO

# Access list: %u is replaced by the name the client logged in with.
ACL = {"device": ["v1/devices/%u/telemetry", "v1/devices/%u/status"], "backend": []}

def may_publish(role, user, topic):
    return any(matches(f.replace("%u", user), topic) for f in ACL[role])

print(matches("v1/devices/+/telemetry", "v1/devices/sim-01/telemetry"))
print(may_publish("device", "sim-01", "v1/devices/sim-02/telemetry"))
