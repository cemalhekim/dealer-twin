"""Generate the two-page English technical proposal from annotated replay frames and timing data."""

from pathlib import Path
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4

here = Path(__file__).resolve().parent
out = here.parents[1] / "output/pdf"
W, H = A4
c = Canvas(str(out / "ASTRA-04S.pdf"), pagesize=A4, invariant=1)
c.setTitle("Astra 04 S | Tabletop blackjack dealer")
c.setAuthor("Dealer Twin")
ink = "#102C36"
green = "#00725E"
gray = "#455F67"
light = "#EAF3F1"
rule = "#C6D9D6"
orange = "#994521"


def line(y):
    c.setStrokeColor(HexColor(rule))
    c.setLineWidth(0.65)
    c.line(38, H - y, W - 38, H - y)


def text(x, y, s, size=11, bold=False, col=ink, right=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x, H - y, s)


def body(x, y, w, s, size=11, step=15, col=gray):
    row = ""
    for word in s.split():
        if c.stringWidth((row + " " + word).strip(), "Helvetica", size) > w:
            text(x, y, row, size, col=col)
            y += step
            row = ""
        row = (row + " " + word).strip()
    text(x, y, row, size, col=col)
    return y


def frame(page, label):
    text(38, 35, "DEALER TWIN     /     Astra 04 S", 10, True, green)
    text(W - 38, 35, label, 9, True, gray, True)
    line(47)
    line(795)
    text(
        38, 814, "ENGINEERING PROPOSAL     /     CONCEPT AND SIMULATION", 8, True, gray
    )
    text(W - 38, 814, f"0{page}   /   02", 9, True, green, True)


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
    text(x, y, title, 13, True, green)
    end = body(x, y + 18, col, desc, 10.7, 13.8)
    if end > limit:
        raise ValueError(f"{title} exceeds column")


def leader(label, x, y, tx, ty):
    """Place selectable labels over the 3D images without altering the source frames."""
    size = 9
    w = c.stringWidth(label, "Helvetica-Bold", size) + 15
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
    c.setFillColor(HexColor("#60EBC4"))
    c.setStrokeColor(HexColor(ink))
    c.setLineWidth(1)
    c.circle(tx, H - ty, 3.2, stroke=1, fill=1)
    c.restoreState()


def heading(title):
    if c.stringWidth(title, "Helvetica-Bold", 23) > width:
        raise ValueError(title)
    text(left, 81, title, 23, True)


def paragraph(x, y, desc, limit):
    if body(x, y, col, desc, 10.6, 13.7) > limit:
        raise ValueError(desc)


frame(1, "SYSTEM DESIGN")
heading("Astra 04 S automated blackjack dealer")
section(
    left,
    112,
    "Abstract",
    "Astra 04 S uses one robot arm to deal physical cards to seven players and the dealer, reveal the hidden card and clear the table. A folding scoop shares the wrist with a suction cup, so the arm can switch tasks without changing tools.",
    190,
)
section(
    right,
    112,
    "A tabletop feeder",
    "An eight-deck holder, or shoe, feeds cards to a fixed pickup pocket near the robot base. While the arm places one card, the feeder prepares the next. The covered path sits above the felt, so the table needs no slot or lift underneath.",
    190,
)
top = 221
text(left, top - 11, "Overall   /   Player view", 13, True, green)
text(right, top - 11, "Card path   /   3D cutaway", 13, True, green)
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
    "In the earlier simulation, the dealer’s hand sits at the centre, with seven player hands around it. The clear box on the left receives used cards. The revised feeder appears in the cutaway.",
    450,
)
paragraph(
    right,
    404,
    "Cards travel from left to right. The cover is removed here to show the cassette halfway through a turn. In play, the cover shields the card from the broadcast cameras.",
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
rows = list(csv.DictReader((here / "timing.csv").open()))
best = min(
    (r for r in rows if r["seats"] == "1234567"), key=lambda r: int(r["opening_ms"])
)
c.setFillColor(HexColor(ink))
c.roundRect(left, H - 778, col, 95, 8, stroke=0, fill=1)
text(left + 12, 703, "FASTEST SIMULATED OPENING DEAL", 10, True, "#62DFBF")
for y, value, label in [
    (733, f"{int(best['opening_ms']) / 1000:.2f} s", "7 players + dealer, 16 cards"),
    (762, best["worst_ms"] + " ms", "Max gap between releases"),
]:
    text(left + 12, y, value, 19, True, "#FFFFFF")
    text(left + 94, y - 2, label, 9.85, False, "#FFFFFF")

section(
    right,
    701,
    "What the simulation measures",
    f"The fastest full-table run starts with one card ready and a {best['kg']} kg tool. Timing includes feeding, turning and arm travel through the final release. Player decisions and collection follow. Hardware testing is still required.",
    779,
)
c.showPage()
frame(2, "ROBOT WRIST   /   SIMULATION")
heading("How one arm deals and clears the table")


def panel(x, y, name, title, desc, label, px, py, tx, ty):
    text(x, y, title, 13, True, green)
    shot(name, x, y + 11, col, col * 680 / 1250)
    k = col / 400
    leader(label, x + k * px, y + 11 + k * py, x + k * tx, y + 11 + k * ty)
    end = body(x, y + 164, col, desc, 10.45, 12.9)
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
    "Reset for the next hand",
    "An operator checks any mismatch between the deal log and discard count before play resumes. To reload, the operator swaps the shoe, checks its ID and feeds one card into the buffer.",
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
    "Test the pickup and reveal with new and worn cards. Check that the scoop clears the raised feeder, that every card reaches the box and that no camera sees the hidden face during a turn.",
    780,
)
c.showPage()
c.save()
