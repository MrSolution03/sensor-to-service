import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "gateway")]


def pytest_sessionstart(session):
    subprocess.run(["make", "-s", "-C", str(ROOT / "firmware"), "all"], check=True)
