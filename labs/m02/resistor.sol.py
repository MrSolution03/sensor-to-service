E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]

def led_resistor(v_supply, v_led, i_amps):
    return (v_supply - v_led) / i_amps

def next_e12(r):
    for decade in (0.1, 1, 10, 100, 1000, 10000, 100000):
        for v in E12:
            if v * decade >= r - 1e-9:
                return v * decade
    raise ValueError("too large")

r = led_resistor(3.3, 2.0, 0.005)
print("exact:", round(r, 1), "ohm, buy:", next_e12(r), "ohm")
