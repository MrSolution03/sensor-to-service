# Should the device send directly, or to the router? Do it with bits, without a library.
def to_int(ip):
    """'192.168.1.10' -> one 32-bit number"""
    return 0  # TODO: four numbers of 8 bits each

def mask(prefix):
    """24 -> a 32-bit number that starts with 24 ones"""
    return 0  # TODO

def same_subnet(a, b, prefix):
    return to_int(a) & mask(prefix) == to_int(b) & mask(prefix)

for b in ("192.168.1.77", "192.168.1.200", "8.8.8.8"):
    print("192.168.1.10/25 ->", b, ":", "direct" if same_subnet("192.168.1.10", b, 25) else "router")
