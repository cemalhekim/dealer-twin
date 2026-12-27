"""The eight contact cases of hibrit.stress02 with the 3.7 kg head (load case: 4.4 kg). Writes out/zorlu-kosullar.json."""
import json
from multiprocessing import Pool
from pathlib import Path
from hibrit.stress02 import CASES, stress
B = [(("Load 4.4 kg" if "mass" in c else n), p, dict(c, mass=4.4 if "mass" in c else 3.7)) for n, p, c in CASES]
if __name__ == "__main__":
    with Pool(4) as pool:
        out = pool.map(stress, B, chunksize=1)
    (Path(__file__).resolve().parents[1]/"out/zorlu-kosullar.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    for v in out: print(v)
