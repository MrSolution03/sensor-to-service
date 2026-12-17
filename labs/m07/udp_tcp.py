"""UDP against TCP on your own computer, with 20 % loss added on purpose.
   python3 udp_tcp.py        Uses only 127.0.0.1: nothing leaves the machine."""
import random, socket, threading

N, LOSS = 200, 0.20
random.seed(1)


def udp():
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind(("127.0.0.1", 0)); rx.settimeout(0.5)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for i in range(N):
        if random.random() >= LOSS:              # we drop the packet ourselves
            tx.sendto(str(i).encode(), rx.getsockname())
    got = []
    try:
        while True:
            got.append(int(rx.recv(100)))
    except TimeoutError:
        pass
    print(f"UDP: sent {N}, received {len(got)}. UDP itself reported no problem.")


def tcp():
    srv = socket.create_server(("127.0.0.1", 0)); got = []

    def serve():
        conn, _ = srv.accept()
        with conn, conn.makefile() as f:
            got.extend(int(l) for l in f)
    t = threading.Thread(target=serve); t.start()
    with socket.create_connection(srv.getsockname()) as s:
        for i in range(N):
            s.sendall(f"{i}\n".encode())
    t.join()
    print(f"TCP: sent {N}, received {len(got)}, in order: {got == sorted(got)}.")


def dead_port():
    s = socket.create_server(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print("UDP to a closed port: sendto returned", u.sendto(b"hi", ("127.0.0.1", port)), "bytes, no error")
    try:
        socket.create_connection(("127.0.0.1", port), timeout=2)
    except ConnectionRefusedError as e:
        print("TCP to a closed port:", e)


udp(); tcp(); dead_port()
