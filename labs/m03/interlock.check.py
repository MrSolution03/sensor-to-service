from itertools import product as _p
for r, c, f, p in _p([False, True], repeat=4):
    out = bool(fan(r, c, f, p))
    assert not (out and not c), f"DANGER: fan runs with the cover open (request={r}, purge={p})"
    assert not (out and f), f"DANGER: fan runs with a fault (request={r}, purge={p})"
    if c and not f: assert out == (r or p), f"With cover closed and no fault, request={r} purge={p} should give {r or p}"
