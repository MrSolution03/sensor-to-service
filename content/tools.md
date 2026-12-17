# Tools and setup
You can start modules 1 to 3 with nothing but this browser. Install the rest when a lesson asks for it. Versions and licences below were checked in December 2026. They change, so follow the links before you decide.

## Get the lab files
Every file shown in the lessons is in the folder `labs` of the course repository. Clone the repository, or download the folder as [labs.zip](labs.zip).

```sh
git clone https://github.com/YOUR-NAME/sensor-to-service.git
cd sensor-to-service
```

## What to install
| Tool | Needed for | Licence and account | Know before you start |
|---|---|---|---|
| Python 3.11 or newer | Labs outside the browser | Free, no account | On Windows, use WSL for the C labs |
| C compiler, make, git | Modules 4 to 6, 8 to 10 | Free, no account | macOS: `xcode-select --install` |
| [Falstad / CircuitJS1](https://www.falstad.com/circuit/) | Circuits | Open source (GPL 2), no account | Runs in the browser |
| [Wokwi](https://wokwi.com) | Firmware on a simulated board | Closed source; free plan for public projects | An account is needed to save |
| [Mosquitto](https://mosquitto.org/download/) 2.x | MQTT broker | Open source (EPL 2 / BSD) | 2.1.2 came out in February 2026. The labs were tested here with 2.0.18 |
| [Wireshark](https://www.wireshark.org/download.html) | Packet capture | Open source (GPL 2) | 5.0 came out in December 2026. Capture only your own lab traffic |
| [TLA+ tools](https://github.com/tlaplus/tlaplus) | Optional lesson 5.5 | Open source (MIT) | Needs Java 11 or newer |
| [Arduino IDE](https://www.arduino.cc/en/software) | Optional real board | Open source, no account | Plus the board package of your vendor |
| [Docker Desktop](https://docs.docker.com/subscription/desktop-license/) or [Podman](https://podman.io) | Optional containers | Docker Desktop: free for personal use, education and small companies. Podman: open source (Apache 2) | The course works without containers |

### macOS
```sh
xcode-select --install
brew install mosquitto sqlite
brew install --cask wireshark
```

On an older Intel Mac, Homebrew may have no ready package and may build from source, which is slow. A Linux virtual machine is then the easier way. If the shell does not find `mosquitto`, look in `$(brew --prefix)/sbin`.

### Debian or Ubuntu
```sh
sudo apt update
sudo apt install build-essential gdb git python3-venv mosquitto mosquitto-clients sqlite3 wireshark
sudo systemctl disable --now mosquitto
```

The last line stops the broker that Ubuntu starts automatically, so that the lab can start its own.

### Check your installation
```sh
cd labs && python3 -m venv .venv && . .venv/bin/activate
pip install -r capstone/requirements.txt
python -m pytest -q test_exercises.py
cd capstone && make -C firmware test && python -m pytest -q
```

You should see `13 passed`, `23 checks, 0 failed` and `108 passed`.

## What each simulator does not model
| Tool | It models | It does not model |
|---|---|---|
| Simulators on this site | One idea each, in JavaScript | Everything listed under "Not modelled" in each box. They send no network traffic |
| Python exercises on this site | Real Python (Pyodide) in a browser sandbox | Your files, network, threads, hardware |
| Falstad | Voltages and currents of ideal parts | Heat, damage, real part tolerances, your firmware |
| Wokwi | Your firmware, pins, buses, many sensors, a virtual Wi-Fi | Electrical damage, currents, real radio conditions, exact timing |
| Firmware on your computer | The real C logic | The chip's memory limits, speed, pins and power |
| Mosquitto on localhost | A real broker with real TLS | Distance, delay, packet loss |

There is no C compiler inside this page. C labs run on your computer or in Wokwi.

## Without internet
After the first visit, the text and simulators work from a local copy: run `python3 -m http.server 8000` in the repository and open `http://localhost:8000`. Python exercises then need your own Python: `python3 labs/m02/resistor.py`. Falstad has a [desktop version](https://github.com/SEVA77/circuitjs1). Wokwi needs a connection on the free plan.

## Which way through the course?
- **No purchase:** do every lab as written and skip the parts marked "Optional hardware". All outcomes and the capstone can be reached. In the notebook, use "Simulated" and "Not verified".
- **With hardware:** buy in stages with the [buying guide](#hardware), and repeat the marked labs on the bench. Compare: where did the simulator and reality differ?
