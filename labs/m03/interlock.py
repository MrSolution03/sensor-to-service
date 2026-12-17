# Safety interlock for a fan: it may run only if it is requested AND the cover
# is closed AND there is no fault. A manual purge may run it without a request,
# but never with the cover open and never with a fault.
from itertools import product

def fan(request, cover_closed, fault, purge):
    return request  # TODO

print("req cover fault purge | fan")
for row in product([False, True], repeat=4):
    print("  ".join(str(int(v)) for v in row), "        |", int(fan(*row)))
