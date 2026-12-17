import random
random.seed(4)

def delay(attempt, jitter):
    d = min(60, 2 ** attempt)
    return d * random.uniform(0.5, 1) if jitter else d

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
