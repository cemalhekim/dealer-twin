"""Replay the sweep with a reserved bay for the parked gantry and stacker."""

from . import h02
from pathlib import Path
import os, runpy, sys, functools


def receiving():
    xml = h02.external()
    # Keep the outer edge, reduce rear wall thickness from 20 to 14 mm.
    start = xml.index('<geom name="biny0"')
    a, b = xml[:start], xml[start:]
    b = b.replace("0.01000 0.10500", "0.00700 0.10500", 1).replace(
        "-0.46000", "-0.46300", 1
    )
    b = b.replace('name="biny0"', 'name="biny0" solref="0.0006 1"')
    return (
        a
        + b
        + '<geom name="bay" class="felt" type="box" size="0.070 0.228 0.105" pos="0.850 -0.228 -0.105"/>'
    )


if __name__ == "__main__":
    if sys.argv[1:] not in (["round"], ["full"]):
        raise SystemExit("round or full")
    h02.configure()
    h02.h.felt = receiving
    h02.h.table = functools.partial(h02.h.table, park=True)
    dest = h02.ROOT / "out/h03"
    (dest / "out").mkdir(parents=True, exist_ok=True)
    os.chdir(dest)
    runpy.run_module("hibrit.export", run_name="__main__")
    p = Path(f"rec_{sys.argv[1]}.json")
    (Path("out") / p).replace(p)
