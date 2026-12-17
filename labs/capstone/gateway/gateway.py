"""Gateway: speaks the serial frame format to one device and MQTT to the broker.

  python gateway/gateway.py --device sim-01 --cmd firmware/build/device
  python gateway/gateway.py --device real-01 --serial /dev/tty.usbserial-XXXX

The password comes from the environment (DEVICE_PASSWORD), never from the code.
"""
import argparse, json, os, shlex, ssl, subprocess, sys, threading, time
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt


def checksum(body: str) -> str:
    x = 0
    for b in body.encode("ascii", "replace"):
        x ^= b
    return f"{x:02X}"


def encode(body: str) -> str:
    return f"${body}*{checksum(body)}"


def decode(frame: str) -> str | None:
    """Return the body, or None if the frame is damaged."""
    if not frame.startswith("$") or "*" not in frame:
        return None
    body, _, cs = frame[1:].rpartition("*")
    return body if body and cs.upper() == checksum(body) else None


def to_message(body: str, device_id: str, now: datetime) -> tuple[int, dict] | None:
    """Turn 'T,boot,seq,age_ms,temp,rh' into the documented JSON message."""
    p = body.split(",")
    if len(p) != 6 or p[0] != "T":
        return None
    try:
        boot, seq, age, t, h = (int(v) for v in p[1:])
    except ValueError:
        return None
    ts = now - timedelta(milliseconds=age)
    return seq, {"schema": 1, "device_id": device_id, "boot_id": boot, "seq": seq,
                 "ts": ts.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                 "temp_c": t / 100, "rh_pct": h / 100}


class Cable:
    """The simulated device is a child process; a real one is a serial port."""
    def __init__(self, cmd=None, port=None, baud=115200):
        self.ser = self.proc = None
        if port:
            import serial                                   # pyserial
            self.ser = serial.Serial(port, baud, timeout=1)
        else:
            self.proc = subprocess.Popen(shlex.split(cmd), stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, text=True, bufsize=1)

    def lines(self):
        if self.proc:
            yield from (l.strip() for l in self.proc.stdout)
        else:
            while True:
                raw = self.ser.readline()
                if raw:
                    yield raw.decode("ascii", "replace").strip()

    def write(self, line: str):
        try:
            if self.proc:
                self.proc.stdin.write(line + "\n"); self.proc.stdin.flush()
            else:
                self.ser.write((line + "\n").encode())
        except (BrokenPipeError, OSError) as e:
            print("cable:", e, file=sys.stderr)

    def close(self):
        if self.proc:
            self.proc.terminate()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", required=True)
    ap.add_argument("--cmd", default="firmware/build/device")
    ap.add_argument("--serial")
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--port", type=int, default=8883)
    ap.add_argument("--ca", default="broker/certs/ca.crt")
    ap.add_argument("--insecure-plaintext", action="store_true",
                    help="no TLS: only for the module 7 lab on localhost")
    a = ap.parse_args()

    base = f"v1/devices/{a.device}"
    cable = Cable(a.cmd, a.serial)
    online = threading.Event()
    waiting: dict[int, int] = {}           # MQTT message id -> device seq
    lock = threading.Lock()

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=a.device)
    if os.environ.get("DEVICE_PASSWORD"):
        c.username_pw_set(a.device, os.environ["DEVICE_PASSWORD"])
    if not a.insecure_plaintext:
        c.tls_set(ca_certs=a.ca, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    c.will_set(f"{base}/status", json.dumps({"online": False}), qos=1, retain=True)
    c.reconnect_delay_set(1, 30)

    def on_connect(cl, u, flags, reason, props):
        if reason.is_failure:
            print("broker refused:", reason, file=sys.stderr); return
        print("broker connected", file=sys.stderr)
        cl.publish(f"{base}/status", json.dumps({"online": True}), qos=1, retain=True)
        online.set(); cable.write(encode("L,1"))

    def on_disconnect(cl, u, flags, reason, props):
        print("broker lost:", reason, file=sys.stderr)
        online.clear(); cable.write(encode("L,0"))
        with lock:
            waiting.clear()

    def on_publish(cl, u, mid, reason, props):
        with lock:
            seq = waiting.pop(mid, None)
        if seq is not None:                # acknowledge only what the broker accepted
            cable.write(encode(f"A,{seq}"))

    c.on_connect, c.on_disconnect, c.on_publish = on_connect, on_disconnect, on_publish
    c.connect_async(a.host, a.port, keepalive=15)
    c.loop_start()

    def keyboard():                        # forward 'sensor off', 'sensor on' to the simulator
        for line in sys.stdin:
            cable.write(line.strip())
    threading.Thread(target=keyboard, daemon=True).start()

    try:
        for line in cable.lines():
            if line.startswith("#"):          # log text from a real board
                print(line, file=sys.stderr); continue
            body = decode(line)
            if body is None:
                print("damaged frame dropped:", line[:60], file=sys.stderr); continue
            if body.startswith("H,"):
                if online.is_set():
                    cable.write(encode("L,1"))
                continue
            msg = to_message(body, a.device, datetime.now(timezone.utc))
            if msg is None:
                print("unknown frame:", body[:60], file=sys.stderr); continue
            if not online.is_set():
                continue                   # no ACK: the device keeps the reading
            seq, payload = msg
            with lock:                     # hold the lock so on_publish sees the mid
                info = c.publish(f"{base}/telemetry", json.dumps(payload), qos=1)
                waiting[info.mid] = seq
            print("sent", json.dumps(payload))
    except KeyboardInterrupt:
        pass
    finally:
        c.publish(f"{base}/status", json.dumps({"online": False}), qos=1, retain=True)
        time.sleep(0.2); c.disconnect(); c.loop_stop(); cable.close()


if __name__ == "__main__":
    main()
