def to_int(ip):
    n = 0
    for part in ip.split("."):
        n = (n << 8) | int(part)
    return n

def mask(prefix):
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF

def same_subnet(a, b, prefix):
    return to_int(a) & mask(prefix) == to_int(b) & mask(prefix)

for b in ("192.168.1.77", "192.168.1.200", "8.8.8.8"):
    print("192.168.1.10/25 ->", b, ":", "direct" if same_subnet("192.168.1.10", b, 25) else "router")
