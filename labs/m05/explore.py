# A tiny model checker: visit EVERY state the model can reach and test a rule in each.
# Model: a device keeps readings in a queue. A gateway receives them and answers ACK.
# The cable may lose a message. Rule: a reading is never in neither place.
from collections import deque

ACK_BEFORE_STORE = True     # the bug. Change to False to repair the design.
READINGS = 3

# state = (next reading, queue on device, message in flight, ack in flight, stored)
START = (1, (), None, None, frozenset())

def moves(s):
    n, q, msg, ack, st = s
    if n <= READINGS:
        yield f"sample {n}", (n + 1, q + (n,), msg, ack, st)
    if q and msg is None and ack is None:
        yield f"send {q[0]}", (n, q, q[0], ack, st)
    if msg is not None:
        yield f"cable loses {msg}", (n, q, None, ack, st)
        if ACK_BEFORE_STORE:
            yield f"gateway ACKs {msg}, then crashes", (n, q, None, msg, st)
        yield f"gateway stores {msg}, then ACKs", (n, q, None, msg, st | {msg})
    if ack is not None:
        yield "cable loses the ACK", (n, q, msg, None, st)
        yield f"device gets ACK {ack}", (n, tuple(x for x in q if x != ack), msg, None, st)

def rule(s):
    n, q, _, _, st = s
    return all(r in q or r in st for r in range(1, n))

seen, todo, bad = {START: None}, deque([START]), None
while todo:
    s = todo.popleft()
    if not rule(s):
        bad = s
        break
    for name, t in moves(s):
        if t not in seen:
            seen[t] = (s, name)
            todo.append(t)

print("states found:", len(seen))
if bad is None:
    print("The rule holds in every reachable state of THIS model.")
else:
    trace, s = [], bad
    while seen[s]:
        s, name = seen[s]
        trace.append(name)
    print("RULE BROKEN. Shortest way to break it:")
    for i, name in enumerate(reversed(trace), 1):
        print(f"  {i}. {name}")
