"""Every browser exercise: the solution must pass its check, the starter must fail it."""
import contextlib, io
from pathlib import Path
import pytest

HERE = Path(__file__).parent
ALL = sorted(p.with_name(p.name.replace(".check.py", "")) for p in HERE.glob("m*/*.check.py"))


def run(p, kind):
    ns = {"__name__": "lab"}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(p.with_name(p.name + kind).read_text(), ns)
        exec(p.with_name(p.name + ".check.py").read_text(), ns)


@pytest.mark.parametrize("p", ALL, ids=lambda p: f"{p.parent.name}-{p.name}")
def test_exercise(p):
    run(p, ".sol.py")
    with pytest.raises(Exception):
        run(p, ".py")
