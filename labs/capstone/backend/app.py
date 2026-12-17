"""Run from the capstone folder:
   uvicorn backend.app:app --port 8000      (see docs/RUNBOOK.md for the settings)
"""
import hmac, json, logging, os, ssl, threading
from contextlib import asynccontextmanager
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import HTMLResponse

from .store import Store
from .validate import Invalid, validate

log = logging.getLogger("backend")


def handle(store: Store, topic: str, payload: bytes):
    """One MQTT message in, one clear outcome out: stored, duplicate, rejected."""
    if topic.endswith("/status"):
        try:
            store.set_online(topic.split("/")[2], json.loads(payload)["online"] is True)
        except (ValueError, KeyError, TypeError, IndexError):
            store.reject(topic, "bad status")
        return "status"
    try:
        m = validate(topic, payload)
        if not store.is_enabled(m["device_id"]):
            raise Invalid("device unknown or disabled")
    except Invalid as e:
        log.warning("rejected %s: %s", topic, e)
        store.reject(topic, str(e))
        return "rejected"
    return "stored" if store.add(m) else "duplicate"


def start_consumer(store: Store) -> mqtt.Client:
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="backend", clean_session=False)
    if os.environ.get("BACKEND_PASSWORD"):
        c.username_pw_set("backend", os.environ["BACKEND_PASSWORD"])
    if os.environ.get("MQTT_TLS", "1") == "1":
        c.tls_set(ca_certs=os.environ.get("MQTT_CA", "broker/certs/ca.crt"),
                  tls_version=ssl.PROTOCOL_TLS_CLIENT)

    def on_connect(cl, u, flags, reason, props):
        if reason.is_failure:
            log.error("broker refused: %s", reason)
        else:
            cl.subscribe([("v1/devices/+/telemetry", 1), ("v1/devices/+/status", 1)])
    c.on_connect = on_connect
    c.ready = threading.Event()            # set when the broker confirmed the subscription
    c.on_subscribe = lambda *a: c.ready.set()
    c.on_message = lambda cl, u, msg: handle(store, msg.topic, msg.payload)
    c.connect_async(os.environ.get("MQTT_HOST", "localhost"),
                    int(os.environ.get("MQTT_PORT", "8883")), keepalive=30)
    c.loop_start()
    return c


def create_app(store: Store | None = None, consume=True) -> FastAPI:
    state = {}

    @asynccontextmanager
    async def life(app):
        state["store"] = store or Store(os.environ.get("DB_PATH", "readings.db"))
        for d in filter(None, os.environ.get("DEVICES", "").split(",")):
            state["store"].register(d, d)
        state["mqtt"] = start_consumer(state["store"]) if consume else None
        yield
        if state["mqtt"]:
            state["mqtt"].disconnect(); state["mqtt"].loop_stop()

    app = FastAPI(title="Environmental monitoring", lifespan=life)

    def auth(x_api_key: str = Header(default="")):
        want = os.environ.get("API_KEY", "")
        # No key configured means nobody gets in: the safe default.
        if not want or not hmac.compare_digest(x_api_key.encode(), want.encode()):
            raise HTTPException(401, "missing or wrong API key")

    @app.get("/health")
    def health():
        m = state["mqtt"]
        return {"ok": True, "broker_connected": bool(m and m.is_connected())}

    @app.get("/api/devices", dependencies=[Depends(auth)])
    def devices():
        return state["store"].devices()

    @app.get("/api/devices/{device_id}/readings", dependencies=[Depends(auth)])
    def readings(device_id: str, limit: int = Query(100, ge=1, le=1000)):
        return state["store"].readings(device_id, limit)

    @app.get("/api/counts", dependencies=[Depends(auth)])
    def counts():
        return state["store"].counts()

    @app.get("/", response_class=HTMLResponse)
    def page():
        return (Path(__file__).parent / "dashboard.html").read_text()

    return app


app = create_app()
