# A battery node repeats a cycle: wake, sample, send, sleep.
# Each row: (name, current in mA, time in s). Example numbers, not a datasheet.
CYCLE = [("boot + sample", 40, 1.0), ("Wi-Fi send", 120, 3.0), ("deep sleep", 0.05, 596.0)]

def average_ma(cycle):
    """Average current: total charge (mA x s) divided by total time (s)."""
    return 1.0  # TODO

def battery_days(capacity_mah, avg_ma, usable=0.7):
    """Days of life if only part of the capacity is really usable."""
    return 0.0  # TODO

avg = average_ma(CYCLE)
print("average:", round(avg, 3), "mA")
print("2000 mAh battery:", round(battery_days(2000, avg), 1), "days")
