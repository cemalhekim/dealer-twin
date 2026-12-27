"""Sensitivity cases triggered by H02 contact-review failures."""

from multiprocessing import Pool
import json
from .stress02 import stress, ROOT

if __name__ == "__main__":
    cases = [
        (f"Stiff {s} m/s", dict(card_E=6.6e9, v_lay=s, v_lay_dealer=s), {})
        for s in (0.65, 0.7, 0.75)
    ]
    cases += [(f"Lip {g} mm", dict(blade_gap=g * 0.001), {}) for g in (-0.15, 0, 0.10)]
    with Pool(3) as pool:
        out = pool.map(stress, cases)
    (ROOT / "engineering/review/retest.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )
