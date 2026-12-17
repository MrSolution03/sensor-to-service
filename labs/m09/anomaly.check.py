_a = detect(data)
assert 60 in _a, "The spike at 60 must be found"
assert any(i >= 90 for i in _a), "The slow drift is missed: the detector learned the fault as normal. Use continue after an alarm."
assert len([i for i in _a if i < 90]) <= 4, "Too many false alarms before position 90"
