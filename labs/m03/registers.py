# An 8-bit control register, like the ones inside real sensor chips:
#   bit 7: ENABLE    bits 4..2: RATE (0-7)    bit 0: ERROR flag
def set_bit(reg, n):
    return reg  # TODO: turn bit n ON, leave the others alone

def clear_bit(reg, n):
    return reg  # TODO: turn bit n OFF

def set_rate(reg, rate):
    return reg  # TODO: write rate into bits 4..2, leave the others alone

def to_signed12(raw):
    return raw  # TODO: a 12-bit two's-complement number: 0xFFF means -1

reg = 0b0000_0001
reg = set_rate(set_bit(reg, 7), 5)
print(f"register = 0b{reg:08b} = 0x{reg:02X}")
print("0xFFF as signed 12-bit:", to_signed12(0xFFF))
