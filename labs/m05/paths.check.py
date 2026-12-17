assert shortest_path("BOOT", "BOOT") == [], "From a state to itself the path is the empty list"
assert shortest_path("BOOT", "OFFLINE") == ["SELFTEST_OK", "LINK_DOWN"], "OFFLINE can be reached in two events"
assert shortest_path("BOOT", "RECOVERY") == ["SELFTEST_OK", "LINK_UP", "UPDATE_REQ", "UPDATE_BAD"], "RECOVERY needs four events"
assert shortest_path("BOOT", "NOWHERE") is None, "An unreachable state must return None, and the search must stop"
