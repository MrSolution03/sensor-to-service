"""Tests GENERATED from the model: every state with every event."""
import json, subprocess
from collections import deque
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "model/device_fsm.json").read_text())
T = {(s, e): to for s, e, to in M["transitions"]}


def shortest_paths():
    """For each state, the shortest list of events that reaches it."""
    paths, todo = {M["initial"]: []}, deque([M["initial"]])
    while todo:
        s = todo.popleft()
        for (a, e), b in T.items():
            if a == s and b not in paths:
                paths[b] = paths[s] + [e]
                todo.append(b)
    return paths


PATHS = shortest_paths()


def run_c(events):
    out = subprocess.run([ROOT / "firmware/build/fsm_cli"], input=" ".join(events),
                         capture_output=True, text=True, check=True)
    return out.stdout.split()


def test_every_state_is_reachable():
    assert set(PATHS) == set(M["states"])


@pytest.mark.parametrize("state", M["states"])
@pytest.mark.parametrize("event", M["events"])
def test_c_matches_model(state, event):
    got = run_c(PATHS[state] + [event])[-1]
    assert got == T.get((state, event), "REJECTED")
