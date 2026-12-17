LOG = [(0, 1), (10, 11), (20, 22), (30, 45), (40, 46), (50, 52), (60, 61), (150, 152), (160, None)]

def r1_percent_on_time(log):
    ok = sum(1 for a, b in log if b is not None and b - a <= 10)
    return 100 * ok / len(log)

def r2_longest_gap(log):
    t = [a for a, _ in log]
    return max((y - x for x, y in zip(t, t[1:])), default=0)

print("R1:", round(r1_percent_on_time(LOG), 1), "% on time (needs 99)")
print("R2: longest gap", r2_longest_gap(LOG), "s (limit 60)")
