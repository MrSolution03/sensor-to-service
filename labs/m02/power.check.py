assert abs(average_ma(CYCLE) - 0.71633) < 0.001, "Add mA x s for every phase, then divide by 600 s"
assert abs(battery_days(2000, 0.71633) - 81.43) < 0.1, "mAh / mA gives hours; 24 hours make a day; use only 70 %"
