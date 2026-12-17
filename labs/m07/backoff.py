# 200 devices lose the broker at the same moment. When do they all come back?
import random
random.seed(4)

def delay(attempt, jitter):
    """Seconds to wait before this attempt (0, 1, 2...). Double each time, at most 60 s.
    With jitter: a random value between 50 % and 100 % of that."""
    return 1  # TODO

def busiest_moment(jitter, devices=200, attempts=6):
    hits = {}
    for _ in range(devices):
        t = 0
        for a in range(attempts):
            t += delay(a, jitter)
            slot = int(t * 10)          # slots of 0.1 s
            hits[slot] = hits.get(slot, 0) + 1
    return max(hits.values())

print("most connections in 0.1 s, no jitter:  ", busiest_moment(False))
print("most connections in 0.1 s, with jitter:", busiest_moment(True))
