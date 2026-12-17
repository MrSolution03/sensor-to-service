# E12 is a common series of resistor values you can really buy.
E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]

def led_resistor(v_supply, v_led, i_amps):
    """Exact resistance in ohms for the wanted LED current."""
    return 0  # TODO: Ohm's law on the voltage LEFT for the resistor

def next_e12(r):
    """The next E12 value that is >= r. Going up keeps the current below the limit."""
    return r  # TODO

r = led_resistor(3.3, 2.0, 0.005)
print("exact:", r, "ohm, buy:", next_e12(r), "ohm")
