"""Model B = Hibrit 02 planned with the calculated head mass (3.7 kg, robot shaft excluded). Repository root, PYTHONPATH=alternatives/hibrit.
python run.py round|full|split|shoe      MuJoCo recording for the viewer, out/model-b/rec_*.json
python run.py seats                      all 127 seat layouts, motion calculation, 3.7 and 4.4 kg"""
import csv, json, os, runpy, sys
from pathlib import Path
from hibrit import h02
MASS = 3.7; HERE = Path(__file__).resolve().parents[1]; OUT = h02.ROOT/"out/model-b"
if __name__ == "__main__":
    w = sys.argv[1]
    if w == "seats":
        from hibrit.screen02 import compare
        rows = [r for m in (3.7, 4.4) for r in compare((f"B {m} kg", "TS2-80", m, h02.SCALE))]
        with open(HERE/"out/oturma-duzenleri.csv", "w", newline="") as f:
            c = csv.writer(f, lineterminator="\n"); c.writerow("case seats cards opening_ms max_ms over_or_at_650 worst_card".split()); c.writerows(rows)
        for m in ("B 3.7 kg", "B 4.4 kg"):
            q = [r for r in rows if r[0] == m]; print(m, len(q), max(q, key=lambda r: r[4]), q[-1], sum(bool(r[5]) for r in q))
    else:
        h02.configure(mass=MASS); OUT.mkdir(parents=True, exist_ok=True); (OUT/"out").mkdir(exist_ok=True); os.chdir(OUT)
        runpy.run_module("hibrit.export", run_name="__main__"); os.replace(f"out/rec_{w}.json", f"rec_{w}.json")
