def set_bit(reg, n):
    return reg | (1 << n)

def clear_bit(reg, n):
    return reg & ~(1 << n) & 0xFF

def set_rate(reg, rate):
    return (reg & ~(0b111 << 2) & 0xFF) | ((rate & 0b111) << 2)

def to_signed12(raw):
    return raw - 4096 if raw & 0x800 else raw

reg = 0b0000_0001
reg = set_rate(set_bit(reg, 7), 5)
print(f"register = 0b{reg:08b} = 0x{reg:02X}")
print("0xFFF as signed 12-bit:", to_signed12(0xFFF))
