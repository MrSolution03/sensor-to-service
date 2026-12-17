assert matches("a/+/c", "a/b/c") and not matches("a/+/c", "a/b/x/c"), "+ matches exactly one level"
assert matches("a/#", "a/b/c/d") and not matches("a/#", "b/c"), "# matches everything below"
assert not matches("a/b", "a/b/c") and not matches("a/b/c", "a/b"), "different length without # is no match"
assert matches("a/#", "a"), "special rule in the MQTT standard: a/# also matches a itself"
assert may_publish("device", "sim-01", "v1/devices/sim-01/telemetry")
assert not may_publish("device", "sim-01", "v1/devices/sim-02/telemetry"), "one device must not write as another"
assert not may_publish("backend", "backend", "v1/devices/sim-01/telemetry"), "the backend only reads"
assert not may_publish("device", "+", "v1/devices/sim-02/telemetry"), "A client named '+' could write as everybody. Refuse names with + # or /"
