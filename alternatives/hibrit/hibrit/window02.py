"""Cross-check the promising 0.75 m/s setting on adjacent speeds and both stocks."""

from multiprocessing import Pool
import json
from .stress02 import stress, ROOT

if __name__ == "__main__":
    cases = [
        (f"{label} {s} m/s", dict(v_lay=s, v_lay_dealer=s, **kw), {})
        for s in (0.74, 0.75, 0.76)
        for label, kw in [("base", {}), ("stiff", {"card_E": 6.6e9})]
    ]
    with Pool(3) as pool:
        out = pool.map(stress, cases)
    (ROOT / "engineering/review/window.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )
