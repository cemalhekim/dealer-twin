"""Generate the two-page English technical proposal from annotated replay frames and timing data."""

from pathlib import Path
import csv
from checks import cleanup, swap_budget
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4

here = Path(__file__).resolve().parent
out = here.parents[1] / "output/pdf"
W, H = A4
c = Canvas(str(out / "ASTRA-04S.pdf"), pagesize=A4, invariant=1)
c.setTitle("Astra 04 S | Tabletop blackjack dealer")
c.setAuthor("Dealer Twin")
ink = "#111111"
gray = "#515154"
rule = "#D2D2D7"
orange = "#FF4B2B"

from io import BytesIO
from fontTools.ttLib import TTFont as VariableFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

for alias, family, weight in [
    ("Body", "Geist", 400),
    ("Label", "MonaSans", 600),
    ("Title", "MonaSans", 800),
    ("Meta", "GeistMono", 500),
]:
    face = VariableFont(here / "fonts" / (family + ".ttf"), recalcTimestamp=False)
    axes = {a.axisTag: a.defaultValue for a in face["fvar"].axes}
    axes["wght"] = weight
    stream = BytesIO()
    instantiateVariableFont(face, axes, inplace=True)
    face["name"].setName("AstraPDF-" + alias, 6, 3, 1, 0x409)
    face.save(stream)
    stream.seek(0)
    pdfmetrics.registerFont(TTFont(alias, stream))


def line(y):
    c.setStrokeColor(HexColor(rule))
    c.setLineWidth(0.65)
    c.line(38, H - y, W - 38, H - y)


def text(x, y, s, size=11, bold=False, col=ink, right=False):
    c.setFont(
        "Meta" if size <= 9 and col != "#FFFFFF" else "Label" if bold else "Body", size
    )
    c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x, H - y, s)


def body(x, y, w, s, size=11, step=15, col=gray):
    row = ""
    for word in s.split():
        if c.stringWidth((row + " " + word).strip(), "Body", size) > w:
            text(x, y, row, size, col=col)
            y += step
            row = ""
        row = (row + " " + word).strip()
    text(x, y, row, size, col=col)
    return y


def frame(page, label):
    c.setFillColor(HexColor(orange))
    c.circle(42, H - 31.5, 3.4, stroke=0, fill=1)
    text(52, 35, "DEALER TWIN  /  ASTRA 04 S", 9, True, ink)
    text(W - 38, 35, label, 9, True, gray, True)
    line(47)
    line(795)
    text(
        38, 814, "ENGINEERING PROPOSAL     /     CONCEPT AND SIMULATION", 8, True, gray
    )
    text(W - 38, 814, f"0{page}   /   02", 9, True, ink, True)


def shot(name, x, y, w, h):
    c.saveState()
    mask = c.beginPath()
    mask.roundRect(x, H - y - h, w, h, 8)
    c.clipPath(mask, stroke=0)
    c.drawImage(str(out / "views" / (name + ".jpg")), x, H - y - h, w, h)
    c.restoreState()


width = W - 76
col = (width - 22) / 2
left, right = 38, W / 2 + 11


def section(x, y, title, desc, limit):
    text(x, y, title, 13, True, ink)
    end = body(x, y + 18, col, desc, 10.1, 13.7)
    if end > limit:
        raise ValueError(f"{title} exceeds column")


def leader(label, x, y, tx, ty):
    """Place selectable labels over the 3D images without altering the source frames."""
    size = 9
    w = c.stringWidth(label, "Label", size) + 15
    anchor = min(max(tx, x + 8), x + w - 8)
    c.saveState()
    for color, stroke in [(ink, 2.4), ("#FFFFFF", 1.15)]:
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(stroke)
        c.line(anchor, H - y - 9, tx, H - ty)
    c.setFillColor(HexColor(ink))
    c.setStrokeColor(HexColor("#FFFFFF"))
    c.setLineWidth(0.55)
    c.roundRect(x, H - y - 18, w, 18, 4, stroke=1, fill=1)
    text(x + 7.5, y + 12, label, size, True, "#FFFFFF")
    c.setFillColor(HexColor(orange))
    c.setStrokeColor(HexColor(ink))
    c.setLineWidth(1)
    c.circle(tx, H - ty, 3.2, stroke=1, fill=1)
    c.restoreState()


def heading(first, accent):
    size = 24
    title = c.beginText(left, H - 82)
    title.setFont("Title", size)
    title.setCharSpace(-0.03 * size)
    for words, color in [(first, ink), (accent, orange)]:
        title.setFillColor(HexColor(color))
        title.textOut(words)
    title.setCharSpace(0)
    c.drawText(title)
    assert (
        c.stringWidth(first + accent, "Title", size) - len(first + accent) * 0.03 * size
        < width
    )


def paragraph(x, y, desc, limit):
    if body(x, y, col, desc, 10.1, 13.5) > limit:
        raise ValueError(desc)


frame(1, "SYSTEM DESIGN")
heading("Astra 04 S", " automated blackjack dealer.")
section(
    left,
    112,
    "Abstract",
    "Astra 04 S uses one robot arm to deal physical cards to seven players and the dealer, reveal the hidden card and clear the table. A folding scoop shares the wrist with a suction cup, so the arm can switch tasks without changing tools.",
    190,
)
rows = list(csv.DictReader((here / "timing.csv").open()))
best = min(
    (r for r in rows if r["seats"] == "1234567"), key=lambda r: int(r["opening_ms"])
)
run = [
    r
    for r in rows
    if all(r[k] == best[k] for k in ("kg", "replenish_ms", "seal_ms", "vent_ms"))
]
assert len(run) == 127
worst = max(int(r["worst_ms"]) for r in run)
assert worst < 650


def status(y, title, value, passed=False):
    x = right + 10
    color = "#087C45" if passed else gray
    c.saveState()
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(1.3)
    c.circle(x, H - y + 3.5, 5.5, stroke=1, fill=0)
    if passed:
        c.setLineWidth(1.5)
        c.line(x - 3, H - y + 3.5, x - 1, H - y + 1.5)
        c.line(x - 1, H - y + 1.5, x + 3, H - y + 5.5)
    else:
        c.line(x, H - y + 6.6, x, H - y + 3.5)
        c.line(x, H - y + 3.5, x + 2.6, H - y + 2)
    c.restoreState()
    text(x + 13, y, title, 10.3, True)
    text(right + col - 4, y, value, 10.3, True, color, True)


_, _, dump = cleanup()
swap = swap_budget(int(best["replenish_ms"]))
text(right, 112, "Our targets", 13, True)
text(right + col, 112, "MODEL & BUDGET CHECKS", 8.5, True, gray, True)
status(135, "Max. deal interval", f"{worst} ms < 650 ms", worst < 650)
status(159, "Shoe change budget", f"{swap:.2f} s < 30 s", swap < 30)
status(183, "Table cleanup", f"{dump:.2f} s < 5 s", dump < 5)
for y in (119, 143, 167, 191):
    c.setStrokeColor(HexColor(rule))
    c.setLineWidth(0.55)
    c.line(right, H - y, right + col, H - y)
top = 221
text(left, top - 11, "Overall   /   Player view", 13, True, ink)
text(right, top - 11, "Card path   /   3D cutaway", 13, True, ink)
shot("player", left, top, col, col * 2 / 3)
shot("feed", right, top, col, col * 2 / 3)
for label, x, y, tx, ty in [
    ("Shoe", 6, 9, 54, 69),
    ("Spring plate", 101, 12, 65, 48),
    ("Roller", 6, 137, 62, 107),
    ("Buffer", 82, 140, 105, 104),
    ("Turn cassette", 111, 49, 131, 90),
    ("Pocket", 195, 70, 200, 112),
]:
    leader(label, right + x, top + y, right + tx, top + ty)
paragraph(
    left,
    404,
    "In this earlier simulation, seven hands surround the dealer’s cards. The clear box on the left receives used cards. The cutaway shows the proposed feeder.",
    450,
)
paragraph(
    right,
    404,
    "The eight-deck holder, or shoe, feeds a fixed pocket near the arm. The cover is removed to show a card turning. The tabletop feeder needs no slot through the felt.",
    450,
)
line(462)
section(
    left,
    484,
    "How the opening deal works",
    "At a full table, each player gets one card before the dealer takes the eighth card face up. The arm repeats the circuit. Only the sixteenth card, the dealer’s second, arrives face down. The arm places it partly over the first.",
    562,
)
section(
    right,
    484,
    "Separate one card at a time",
    "A spring plate presses the face-up stack against a roller. The roller draws the bottom card into a waiting area called the buffer. A thickness sensor checks for two cards stuck together before a sliding guide advances the card.",
    562,
)
section(
    left,
    588,
    "Who directs the arm?",
    "The game server selects the next seat. A Beckhoff controller running TwinCAT 3 coordinates feeding and pickup. The CS9 motion controller guides the Stäubli TS2-80 robot arm from the pocket to the selected seat and back.",
    665,
)
section(
    right,
    588,
    "Keep the dealer’s card private",
    "Ordinary cards pass straight through the cassette. For the dealer’s second card, the cassette turns 180° under the cover. A sensor checks that the back faces up before the card slides out to the same pickup pocket.",
    665,
)
line(679)
section(
    left,
    701,
    "Deal time across 127 seat layouts",
    f"With a {best['kg']} kg tool and one card ready, the longest opening interval was {worst} ms. We timed the first command to release, then each gap between releases. At seven seats, 16 cards took {int(best['opening_ms']) / 1000:.2f} s.",
    781,
)
section(
    right,
    701,
    "Table cleanup in the 19-card replay",
    "The earlier simulation includes collection and unloading. The arm moves into position during payout. From cleanup start to gate closure and the dump signal, all 19 cards reach the box in 4.74 s. Full reset is a separate test.",
    781,
)
c.showPage()
frame(2, "ROBOT WRIST   /   SIMULATION")
heading("How one arm ", "deals and clears the table.")


def panel(x, y, name, title, desc, label, px, py, tx, ty):
    text(x, y, title, 13, True, ink)
    shot(name, x, y + 11, col, col * 680 / 1250)
    k = col / 400
    leader(label, x + k * px, y + 11 + k * py, x + k * tx, y + 11 + k * ty)
    end = body(x, y + 164, col, desc, 10.1, 13.1)
    if end > y + 218:
        raise ValueError(title)


panel(
    left,
    113,
    "wrist",
    "01   Carry the card to the felt",
    "One wrist carries both tools. At the feeder, a short slide lowers the suction cup to pick up a card. Here the arm is placing it on the felt. The scoop stays folded so its rollers clear the table.",
    "Folded scoop",
    14,
    142,
    149,
    48,
)
panel(
    right,
    113,
    "seal",
    "02   Release the card",
    "This close-up shows the same placement. A vacuum switch checks that the Schmalz SUF 25 cup has a seal before the arm moves. At the target seat, the valve admits air to release the card.",
    "Vacuum cup",
    230,
    55,
    218,
    134,
)
panel(
    left,
    350,
    "sweep",
    "03   Gather the cards",
    "After payout, the scoop pivots down. Its flexible lip slides under the card edges as three powered rollers pull them inside. A spring plate holds the stack in place while the arm crosses the table.",
    "Intake rollers",
    13,
    28,
    164,
    119,
)
panel(
    right,
    350,
    "dump",
    "04   Empty the scoop",
    "The arm centres the scoop over the clear discard box. A servo opens the bottom gate so the stack drops together. The gate closes before the next deal. The stack remains visible.",
    "Open gate",
    274,
    142,
    236,
    130,
)

line(572)
section(
    left,
    593,
    "Revealing the dealer’s card",
    "The dealer’s hidden card overlaps the face-up card by 30 mm. After the players act, the cup lifts the lower card and draws it away. This tips the upper card over onto the felt, revealing its face.",
    666,
)
section(
    right,
    593,
    "Shoe change budget (untested)",
    "With an operator and spare shoe ready, allow 2 s to stop, 20 s to swap, 3 s for ID checks and restart, and 0.52 s to feed the first card. This is a planning estimate, not a measured time.",
    666,
)

line(678)
section(
    left,
    701,
    "When play pauses",
    "A camera checks where each card lands. A double feed, failed pickup or misplaced card stops the next delivery. An operator compares the table with the last confirmed deal before restarting.",
    780,
)
section(
    right,
    701,
    "Prototype checks",
    "Time the manual shoe change and full reset with the new feeder. Check the discard count against the deal log. Test speed, grip and reveal with worn cards and verify privacy from every camera.",
    780,
)
c.showPage()
c.save()
