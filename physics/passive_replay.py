"""Generate full table motion with the same passive bench as the engineering report."""

import json
from pathlib import Path

from .flip_bench import schedule
from .run_scenario import run


def export():
    s, m, drive = schedule("p35")
    data = run(fps=100, script=(s, m), drive=drive, probe=drive.probe)
    data["meta"]["passive"] = True
    assert not drive.overloads
    assert data["meta"]["marks"].get("turn") is not None
    data["captions"][0]["text"] = (
        "Vantuz kartı 72 mm kaydırır. Kol durur, kart pasif pabuçları açar ve mil 180° döner."
    )
    path = Path("out/cad/replay.json")
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(
        len(data["frames"]), data["captions"][0], sum(v["ok"] for v in data["checks"])
    )


if __name__ == "__main__":
    export()
