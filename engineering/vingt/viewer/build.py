"""Builds "VINGT-Player.html", one file that runs offline.

python build.py <round.json> <node_modules with esbuild and three>
"""
import json, os, re, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
data = json.loads(Path(sys.argv[1]).read_text())
modules = Path(sys.argv[2]).resolve()
meta, marks = data["meta"], data["meta"]["marks"]
ms = [round(v * 1000) for v in meta["timing"]["deal_cycles"]]
opening, clean, split = meta["timing"]["opening"], meta["timing"]["cleanup_total"], marks["split"]

CHAPTERS = [
    ("Opening deal", "The feeder on the felt draws each card from the shoe and lays it face up in the open pocket. The cup lifts it out and the arm carries it to its seat."),
    ("Cards 15 and 16", "While the arm deals card 15, the covered cassette turns card 16 over. The dealer’s hole card reaches the pocket face down."),
    ("Player decisions", "Action moves from seat 1 to seat 7. Seat 2 hits and seat 3 doubles. The dealer’s hole card stays face down."),
    ("Dealer reveal", "The cup lifts the edge of the 6♦. Contact turns the 10♣ face up. The arm returns the 6♦ to the felt."),
    ("Dealer draw", "The dealer draws on 16 and stands on 17 or higher."),
    ("Settlement", "The dealer stands on 19. Each hand is compared with the dealer’s total. A tie returns the stake."),
    ("Lower the scoop", "The scoop unfolds to the felt. All three rollers turn inward."),
    ("Collect the centre", "The lip slides under the dealer’s cards and the rollers pull them in."),
    ("Move to seat 1", "The scoop tilts back 26° to hold the cards, moves to the start of the arc and lowers again."),
    ("Sweep seats 1–7", "The scoop follows the cards along a 620 mm radius. Both split hands lie on the same path. A 0.40 m exit gives the last cards time to settle."),
    ("Unload the stack", "Above the discard box the pressure plate lifts and the base opens. All 21 cards drop together."),
    ("Ready for the next hand", "The base closes and the arm returns to the feeder."),
]
for i, (cap, (title, text)) in enumerate(zip(data["captions"], CHAPTERS, strict=True), 1):
    cap.update(title=f"{i} · {title}", text=text)

last = data["frames"][-1]["b"]
(bx, by), (bw, bd) = meta["bin"]["pos"], meta["bin"]["inner"]
rest = [last[meta["tracked"].index(c)] for c in meta["cards"]]
inside = sum(abs(p[0] - bx) < bw / 2 and abs(p[1] - by) < bd / 2 for p in rest)
gap = meta["gaps"]  # written by clearance.py
data["checks"] = [
    dict(name="Every card under 650 ms", ok=max(ms) < 650, detail=f"Slowest of the {len(ms)} cards in this round: {max(ms)} ms. Motion calculation with a 3 kg tool."),
    dict(name="Opening deal under 10.40 s", ok=opening < 10400, detail=f"16 cards in {opening / 1000:.2f} s."),
    dict(name="Split without a pause", ok=all(v < 650 for v in split["steps"]), detail=f"Move one card aside in {split['steps'][0]} ms, then deal two cards in {split['steps'][1]} and {split['steps'][2]} ms."),
    dict(name="Cleanup under 5 s", ok=clean < 5, detail=f"{clean:.2f} s including unloading. The arm starts beside the dealer’s cards."),
    dict(name=f"{inside} of {len(ms)} cards in the discard box", ok=inside == len(ms), detail="MuJoCo contact simulation of the whole sweep and the drop."),
    dict(name="Tool clears the feeder", ok=min(gap.values()) > 0.005, detail=f"Smallest gap over the whole round: {min(gap.values()) * 1000:.1f} mm, between the wrist tool and the feeder covers. The cup itself enters the pocket to pick cards."),
]
assert all(c["ok"] for c in data["checks"]), data["checks"]

names = {15: "16 · hole card", 16: "17 · hit", 17: "18 · double", 18: "19 · split, hand 1", 19: "20 · split, hand 2", 20: "21 · dealer"}
rows = "".join(
    f'<tr><td>{names.get(i, i + 1)}</td><td>{v} ms</td><td>&lt; 650 ms</td><td class="ok">✓</td></tr>' for i, v in enumerate(ms)
)
code = subprocess.check_output(
    [modules / ".bin/esbuild", here / "src/main.js", "--bundle", "--format=iife", *([] if os.environ.get("DEBUG") else ["--minify"]), "--charset=utf8"],
    env={**os.environ, "NODE_PATH": str(modules)}, text=True,
)
page = (here / "src/page.html").read_text()
for key, value in {
    "CSS": (here / "src/viewer.css").read_text(), "ROWS": rows, "N": str(len(data["checks"])),
    "SLOW": str(max(ms)), "MEAN": str(round(sum(ms) / len(ms))), "OPEN": f"{opening / 1000:.2f}",
    "CLEAN": f"{clean:.2f}", "SPLIT": f"{split['total'] / 1000:.2f}", "DURATION": f"{meta['duration']:.2f}",
    "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")), "CODE": code.replace("</script", "<\\/script"),
}.items():
    page = page.replace(f"@{key}@", value)
visible = page.replace(code, "")
leftover = re.search(r"astra|04-s|shuttle", visible, re.I) or re.search(r"[ıİşŞğĞ]", visible)
assert not leftover, leftover
out = here.parents[2] / "out/exports/VINGT-Player.html"
out.write_text(page)
print(out.name, len(page) // 1024, "KB", gap)
