"""Measure how much of the orientation problem is due to the long free fall."""

from . import h02
from pathlib import Path
import sys, os, runpy, functools


def tray(depth):
    xml = h02.external()
    return xml.replace(
        "0.57000 -0.22500 -0.21500", f"0.57000 -0.22500 {-depth / 1000 - 0.005:.6f}"
    )


if __name__ == "__main__":
    depth = int(sys.argv.pop())
    h02.configure()
    h02.h.felt = functools.partial(tray, depth)
    h02.h.table = functools.partial(h02.h.table, park=True)
    dest = h02.ROOT / "out/h04" / str(depth)
    (dest / "out").mkdir(parents=True, exist_ok=True)
    os.chdir(dest)
    runpy.run_module("hibrit.export", run_name="__main__")
    p = Path(f"rec_{sys.argv[1]}.json")
    (Path("out") / p).replace(p)
