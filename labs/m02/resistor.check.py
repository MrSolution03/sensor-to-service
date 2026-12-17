assert abs(led_resistor(3.3, 2.0, 0.005) - 260) < 0.01, "The resistor only sees 3.3 - 2.0 = 1.3 V"
assert abs(next_e12(260) - 270) < 0.01, "After 220 comes 270"
assert abs(next_e12(270) - 270) < 0.01, "An exact match should stay the same"
assert abs(next_e12(830) - 1000) < 0.01, "After 820 the series starts again at 1000"
