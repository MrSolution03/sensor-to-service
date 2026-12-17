# Requirement R1: 99 % of readings reach the service within 10 s of sampling.
# Requirement R2: no silent gap longer than 60 s between samples.
# Each row: (time sampled in s, time stored in s). None = never stored.
LOG = [(0, 1), (10, 11), (20, 22), (30, 45), (40, 46), (50, 52), (60, 61), (150, 152), (160, None)]

def r1_percent_on_time(log):
    """Percent of readings stored within 10 s. A lost reading is NOT on time."""
    return 0.0  # TODO

def r2_longest_gap(log):
    """Longest time in seconds between two neighbouring samples."""
    return 0  # TODO

print("R1:", round(r1_percent_on_time(LOG), 1), "% on time (needs 99)")
print("R2: longest gap", r2_longest_gap(LOG), "s (limit 60)")
