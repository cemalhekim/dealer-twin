"""Re-run the reference cases without replacing the imported recordings."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import mujoco
import numpy


def main():
    source = Path(__file__).resolve().parent
    env = dict(os.environ, PYTHONPATH=str(source))
    results = {"mujoco": mujoco.__version__, "numpy": numpy.__version__}
    with tempfile.TemporaryDirectory(dir=source / "out") as tmp:
        folder = Path(tmp).resolve()
        out = folder / "out"
        out.mkdir()

        def run(*cmd):
            subprocess.run(
                [sys.executable, *cmd],
                cwd=folder,
                env=env,
                check=True,
                stdout=subprocess.DEVNULL,
            )

        cases = ("round", "shoe", "full")
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(run, "-m", "hibrit.export", case) for case in cases]
            jobs.append(pool.submit(run, "-m", "hibrit.pace", "300", "3"))
            for job in jobs:
                job.result()
        for case in cases:
            data = json.loads((out / f"rec_{case}.json").read_text())
            m = data["metrics"]
            if case == "round":
                prev = data["t_start"]
                intervals = []
                for item in data["lays"]:
                    start = prev if item["kind"] == "initial" else item["req"]
                    intervals.append(item["rest"] - start)
                    prev = item["rest"]
                results[case] = {
                    "worst_ms": round(max(intervals) * 1000),
                    **{k: m[k] for k in ("deal16", "clear", "left", "hole_seen")},
                }
            else:
                results[case] = m
        results["pace"] = json.loads((out / "pace.json").read_text())
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
