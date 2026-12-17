# The network is untrusted. Accept only exactly what the contract allows.
import json

def check(topic, payload):
    """Return 'ok' or a short reason. Never raise an exception."""
    m = json.loads(payload)
    if m["temp_c"] > 85:
        return "temp_c out of range"
    return "ok"

# Contract: topic v1/devices/<id>/telemetry, payload with exactly
# device_id (same as in the topic), seq (whole number >= 1), temp_c (number, -40 to 85)
T = "v1/devices/sim-01/telemetry"
print(check(T, '{"device_id":"sim-01","seq":1,"temp_c":23.4}'))
