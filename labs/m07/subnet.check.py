assert to_int("0.0.1.2") == 258, "to_int: shift left by 8 bits before adding the next part"
assert to_int("192.168.1.10") == 3232235786, "to_int: check the order of the four parts"
assert mask(24) == 0xFFFFFF00 and mask(0) == 0 and mask(32) == 0xFFFFFFFF, "mask: n ones on the left, then zeros, kept to 32 bits"
assert same_subnet("192.168.1.10", "192.168.1.77", 25) and not same_subnet("192.168.1.10", "192.168.1.200", 25)
