"""Speak MQTT 3.1.1 by hand, byte by byte, to a broker on this computer.
   Terminal 1:  mosquitto -v -p 1883        (started like this, it listens on this computer only)
   Terminal 2:  python3 mqtt_bytes.py"""
import socket


def text(s):                       # MQTT text = 2-byte length + UTF-8 bytes
    b = s.encode()
    return len(b).to_bytes(2, "big") + b


def packet(first_byte, body):
    assert len(body) < 128, "longer packets need a multi-byte length"
    return bytes([first_byte, len(body)]) + body


def show(name, b):
    print(f"{name:9}", b.hex(" "))


s = socket.create_connection(("127.0.0.1", 1883), timeout=3)
connect = packet(0x10, text("MQTT") + bytes([4, 0x02]) + (30).to_bytes(2, "big") + text("by-hand"))
show("CONNECT", connect); s.sendall(connect)
answer = s.recv(4); show("CONNACK", answer)
assert answer == bytes([0x20, 2, 0, 0]), "the broker refused us"

body = text("lab/hello") + (1).to_bytes(2, "big") + b"23.45"    # QoS 1 needs an id
publish = packet(0x32, body)                                   # 0x3_ PUBLISH, _2 = QoS 1
show("PUBLISH", publish); s.sendall(publish)
answer = s.recv(4); show("PUBACK", answer)
assert answer == bytes([0x40, 2, 0, 1])
s.sendall(packet(0xE0, b"")); s.close()
print("The broker confirmed message 1.")
