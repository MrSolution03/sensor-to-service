# Runbook: environmental monitoring (lab version)

Everything runs on one computer. Run all commands from `labs/capstone`.

## 1. First start
1. `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`
2. `make -C firmware all`
3. `./broker/make_certs.sh` (broker certificate: 30 days; CA: 365 days)
4. `./broker/add_user.sh backend` and `./broker/add_user.sh sim-01`. Each prints a password once. Store it in a password manager.

## 2. Daily start, in this order
| Step | Command | Good sign |
|---|---|---|
| Broker | `mosquitto -c broker/mosquitto.conf` | no error, keeps running |
| Backend | set the variables below, then `uvicorn backend.app:app --port 8000` | `/health` shows `broker_connected: true` |
| Device | set `DEVICE_PASSWORD`, then `python gateway/gateway.py --device sim-01` | lines that start with `sent` |

| Variable | Meaning | Default |
|---|---|---|
| `BACKEND_PASSWORD` | MQTT password of the user `backend` | none |
| `API_KEY` | key for the API; without it every request is refused | none |
| `DEVICES` | comma-separated device ids to add to the inventory | none |
| `DB_PATH` | database file | `readings.db` |
| `MQTT_HOST`, `MQTT_PORT`, `MQTT_CA` | broker address and CA file | `localhost`, `8883`, `broker/certs/ca.crt` |
| `SAMPLE_MS` | sampling period of the simulated device | `2000` |

The very first time, the backend must connect before the devices: the broker keeps messages only for clients it knows.
The broker's memory is in `broker/data/`. If you delete it, this counts as a first time again.

## 3. Find a fault
| Symptom | First layer to check | Command |
|---|---|---|
| Gateway prints `broker lost` again and again | broker process, then certificate date | `openssl x509 -in broker/certs/server.crt -noout -enddate` |
| `broker refused: Not authorized` | user or password | broker log |
| Gateway prints `sent`, dashboard empty | backend checks | `sqlite3 readings.db "SELECT * FROM rejects ORDER BY at DESC LIMIT 5"` |
| State `FAULT` in the device log | sensor, wiring, power | device log |
| Old last-seen time | go from the device towards the service | all of the above |

## 4. Regular work
- Weekly: `sqlite3 readings.db ".backup 'backup.db'"`, then open the copy and count the rows.
- Every month: restore a backup on a test folder. Renew the certificate 14 days before its end.
- Retention: `python3 -c "from backend.store import Store; print(Store('readings.db').purge(days=30))"`
- Watch: age of the newest reading, number of rejects, disk space, certificate end date.

## 5. Update
1. Tests: `make -C firmware test && python -m pytest -q`
2. Backup. 3. Update one device and wait one day. 4. Update the rest in groups.
5. Going back: check out the previous git tag, build, start. The database format must still fit.

## 6. Remove a device
1. `UPDATE devices SET enabled=0 WHERE device_id='...'`
2. `mosquitto_passwd -D broker/passwd ID`, then restart the broker (or send it SIGHUP)
3. Delete keys and data from the device. 4. Update the inventory. 5. Keep or delete its readings, as your data policy says.

## 7. Known limitations
- The serial cable between device and gateway is not encrypted and not authenticated. Both must stand in a protected place.
- One backend, one broker, one disk: no redundancy.
- Passwords are passed through environment variables; other programs of the same user can read them.
- Firmware update is modelled, but not implemented on a chip.
- Times depend on the clock of the gateway.
