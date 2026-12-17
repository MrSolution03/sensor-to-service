CYCLE = [("boot + sample", 40, 1.0), ("Wi-Fi send", 120, 3.0), ("deep sleep", 0.05, 596.0)]

def average_ma(cycle):
    return sum(i * t for _, i, t in cycle) / sum(t for _, _, t in cycle)

def battery_days(capacity_mah, avg_ma, usable=0.7):
    return capacity_mah * usable / avg_ma / 24

avg = average_ma(CYCLE)
print("average:", round(avg, 3), "mA")
print("2000 mAh battery:", round(battery_days(2000, avg), 1), "days")
