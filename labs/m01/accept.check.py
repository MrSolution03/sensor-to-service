assert abs(r1_percent_on_time(LOG) - 700/9) < 0.01, "R1: count late AND lost readings as failures (7 of 9 are on time)"
assert r1_percent_on_time([(0, 10)]) == 100, "R1: exactly 10 s is still on time"
assert r2_longest_gap(LOG) == 90, "R2: look at the jump between 60 s and 150 s"
