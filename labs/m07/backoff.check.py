assert [delay(a, False) for a in range(8)] == [1, 2, 4, 8, 16, 32, 60, 60], "Without jitter: 1, 2, 4, 8, 16, 32, then never more than 60"
_d = [delay(3, True) for _ in range(300)]
assert min(_d) >= 4 and max(_d) <= 8 and len(set(_d)) > 50, "With jitter, attempt 3 must be a random value between 4 and 8"
