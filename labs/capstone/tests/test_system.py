"""System test: real C device + gateway + real broker with TLS + backend.
Skipped if mosquitto is not installed. Everything runs on this computer."""
import os, shutil, socket, subprocess, sys, time
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest
from backend.app import start_consumer
from backend.store import Store

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("mosquitto"), reason="mosquitto not installed")


def wait(cond, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.1)
    return False


class Lab:
    def __init__(self, tmp):
        self.dir = tmp
        shutil.copytree(ROOT / "broker", tmp / "broker", ignore=shutil.ignore_patterns("certs", "passwd"))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]
        conf = tmp / "broker/mosquitto.conf"
        text = conf.read_text().replace("8883", str(self.port))
        conf.write_text(text + ("\nuser root\n" if os.getuid() == 0 else ""))
        self.sh("broker/make_certs.sh")
        self.pw = {u: self.sh("broker/add_user.sh", u).strip() for u in ("sim-01", "sim-02", "backend")}
        self.broker = self.gw = None

    def sh(self, *cmd):
        return subprocess.run(["sh", *cmd], cwd=self.dir, check=True, capture_output=True, text=True).stdout

    def start_broker(self):
        self.broker = subprocess.Popen(["mosquitto", "-c", "broker/mosquitto.conf"], cwd=self.dir,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert wait(lambda: socket.socket().connect_ex(("127.0.0.1", self.port)) == 0, 5)

    def stop_broker(self):
        self.broker.terminate(); self.broker.wait()

    def start_gateway(self, device="sim-01", password=None):
        env = os.environ | {"DEVICE_PASSWORD": password or self.pw[device], "SAMPLE_MS": "200"}
        self.gw = subprocess.Popen(
            [sys.executable, str(ROOT / "gateway/gateway.py"), "--device", device, "--port", str(self.port),
             "--ca", "broker/certs/ca.crt", "--cmd", str(ROOT / "firmware/build/device")],
            cwd=self.dir, env=env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=open(self.dir / "gw.log", "w"), text=True)

    def log(self):
        return (self.dir / "gw.log").read_text()


@pytest.fixture
def lab(tmp_path, monkeypatch):
    l = Lab(tmp_path)
    l.start_broker()
    monkeypatch.setenv("BACKEND_PASSWORD", l.pw["backend"])
    monkeypatch.setenv("MQTT_PORT", str(l.port))
    monkeypatch.setenv("MQTT_CA", str(tmp_path / "broker/certs/ca.crt"))
    l.store = Store(str(tmp_path / "t.db")); l.store.register("sim-01", "bench")
    l.consumer = start_consumer(l.store)
    assert l.consumer.ready.wait(10)                        # subscribed: from now on nothing may be lost
    yield l
    l.consumer.disconnect(); l.consumer.loop_stop()
    if l.gw: l.gw.terminate(); l.gw.wait()
    l.stop_broker()


def n(lab): return lab.store.counts()["readings"]


def test_normal_path_then_broker_outage_loses_nothing(lab):
    lab.start_gateway()
    assert wait(lambda: n(lab) >= 5)
    lab.stop_broker(); time.sleep(3); lab.start_broker()
    before = n(lab)
    assert wait(lambda: n(lab) >= before + 20, 40), lab.log()
    seqs = sorted(r["seq"] for r in lab.store.readings("sim-01", 1000))
    assert seqs == list(range(1, len(seqs) + 1))            # no gap, no duplicate


def test_broker_remembers_the_backend_across_a_restart(lab):
    """Regression: the broker restarts and the device returns BEFORE the backend."""
    lab.consumer.disconnect(); lab.consumer.loop_stop()
    lab.stop_broker(); lab.start_broker()
    lab.start_gateway()
    assert wait(lambda: "--LINK_UP--> ONLINE" in lab.log())
    time.sleep(2)                                           # readings arrive, nobody listens
    lab.consumer = start_consumer(lab.store)
    assert wait(lambda: n(lab) >= 15)
    seqs = sorted(r["seq"] for r in lab.store.readings("sim-01", 1000))
    assert seqs == list(range(1, len(seqs) + 1))


def test_wrong_password_is_refused(lab):
    lab.start_gateway(password="wrong")
    assert wait(lambda: "refused" in lab.log())
    assert n(lab) == 0


def test_sensor_failure_and_recovery(lab):
    lab.start_gateway()
    assert wait(lambda: n(lab) >= 2)
    lab.gw.stdin.write("sensor off\n"); lab.gw.stdin.flush()
    assert wait(lambda: "--SENSOR_FAIL--> FAULT" in lab.log())
    frozen = n(lab); time.sleep(1); assert n(lab) <= frozen + 2
    lab.gw.stdin.write("sensor on\n"); lab.gw.stdin.flush()
    assert wait(lambda: n(lab) >= frozen + 5)


def test_one_device_cannot_write_as_another(lab):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="sim-02")
    c.username_pw_set("sim-02", lab.pw["sim-02"]); c.tls_set(ca_certs=str(lab.dir / "broker/certs/ca.crt"))
    c.connect("localhost", lab.port); c.loop_start()
    c.publish("v1/devices/sim-01/telemetry", b"{}", qos=1).wait_for_publish(5)
    time.sleep(0.5); c.disconnect(); c.loop_stop()
    assert lab.store.counts() == {"readings": 0, "rejects": 0}   # the broker dropped it


def test_untrusted_ca_is_refused(lab):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.tls_set()   # system CAs only
    with pytest.raises(Exception, match="(?i)certificate"):
        c.connect("localhost", lab.port)
