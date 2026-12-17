import json

def check(topic, payload):
    p = topic.split("/")
    if len(p) != 4 or p[:2] != ["v1", "devices"] or p[3] != "telemetry":
        return "bad topic"
    try:
        m = json.loads(payload)
    except ValueError:
        return "not JSON"
    if not isinstance(m, dict) or set(m) != {"device_id", "seq", "temp_c"}:
        return "wrong fields"
    if m["device_id"] != p[2]:
        return "identity mismatch"
    if type(m["seq"]) is not int or m["seq"] < 1:
        return "bad seq"
    if type(m["temp_c"]) not in (int, float) or not -40 <= m["temp_c"] <= 85:
        return "temp_c out of range"
    return "ok"

T = "v1/devices/sim-01/telemetry"
print(check(T, '{"device_id":"sim-01","seq":1,"temp_c":23.4}'))
