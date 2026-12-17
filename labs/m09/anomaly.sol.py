import random
random.seed(2)
data = [22 + random.gauss(0, 0.15) for _ in range(120)]
data[60] = 30.0
for i in range(90, 120): data[i] += (i - 90) * 0.12

def detect(values, alpha=0.1, limit=4.0, warmup=20):
    mean, dev, alarms = values[0], 0.5, []
    for i, v in enumerate(values):
        error = abs(v - mean)
        if i >= warmup and error > limit * dev:
            alarms.append(i)
            continue
        mean += alpha * (v - mean)
        dev += alpha * (error - dev)
    return alarms

print("alarms at:", detect(data))
