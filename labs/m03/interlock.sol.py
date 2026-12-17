from itertools import product

def fan(request, cover_closed, fault, purge):
    return (request or purge) and cover_closed and not fault

print("req cover fault purge | fan")
for row in product([False, True], repeat=4):
    print("  ".join(str(int(v)) for v in row), "        |", int(fan(*row)))
