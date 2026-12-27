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
c.setTitle("ASTRA 04-S | Tabletop blackjack dealer")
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
    text(38, 35, "DEALER TWIN     /     ASTRA 04-S", 10, True, green)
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


def heading(x, title):
    if c.stringWidth(title, "Helvetica-Bold", 19) > col:
        raise ValueError(title)
    text(x, 81, title, 19, True)


def paragraph(x, y, desc, limit):
    if body(x, y, col, desc, 10.6, 13.7) > limit:
        raise ValueError(desc)


frame(1, "SYSTEM DESIGN")
heading(left, "Automated blackjack")
section(
    left,
    111,
    "Abstract",
    "ASTRA 04-S uses one robot arm to deal physical cards, turn over the dealer’s hidden card and collect every hand. A tabletop feeder prepares the next card while the arm moves. This keeps the playing surface intact and avoids a second robot.",
    208,
)
text(left, 238, "Overall   /   Player view", 13, True, green)
shot("player", left, 250, col, col * 2 / 3)
paragraph(
    left,
    434,
    "In this earlier simulation, seven players face the dealer’s two cards at the centre. The clear box on the left receives used cards. The proposed tabletop feeder is shown separately on the right.",
    503,
)
section(
    left,
    532,
    "Who controls the deal?",
    "The game server tells the robot which seat needs a card. A Beckhoff controller running TwinCAT 3 coordinates feeding and pickup. The CS9 motion controller guides the Stäubli TS2-80 robot arm between the feeder and the seats.",
    632,
)
section(
    left,
    661,
    "What changes on the table?",
    "The shoe and the delivery mechanism sit on the felt near the robot base. The covered path ends within the arm’s reach. No opening through the table or lift underneath is needed.",
    780,
)

heading(right, "The tabletop feeder")
section(
    right,
    111,
    "One pickup point",
    "The shoe is an eight-deck card holder. The feeder delivers each card to the same shallow pocket. The arm can return to one known position after every delivery. Only the dealer’s hidden card needs to turn over before it reaches that pocket.",
    208,
)
text(right, 238, "Card path   /   3D cutaway", 13, True, green)
top = 250
shot("feed", right, top, col, col * 1050 / 2050)
for label, x, y, tx, ty in [
    ("Shoe", 7, 24, 52, 54),
    ("Roller", 6, 102, 70, 86),
    ("Buffer", 84, 106, 108, 83),
    ("Turn cassette", 102, 10, 131, 72),
    ("Pocket", 195, 46, 192, 92),
]:
    leader(label, right + x, top + y, right + tx, top + ty)
paragraph(
    right,
    397,
    "The opaque cover is removed here to show a card halfway through its turn. Cards travel from left to right.",
    447,
)
section(
    right,
    467,
    "Separate one card",
    "A spring presses the face-up stack against a roller. The roller draws the bottom card into a waiting area called the buffer. A thickness sensor checks for two cards stuck together before a sliding guide moves the card forward.",
    555,
)
section(
    right,
    580,
    "Protect the hidden card",
    "Most cards pass straight through. For the dealer’s second card, the cassette rotates 180° inside the cover. A sensor checks that the back faces up before the card slides into view.",
    662,
)
section(
    right,
    690,
    "Check before advancing",
    "The controller waits for the arm to clear the pocket before moving the next card. A camera checks the landing position. A double feed, failed pickup or misplaced card pauses play for an operator to check the last confirmed deal.",
    784,
)
c.showPage()

frame(2, "ROBOT WRIST   /   SIMULATION")
heading(left, "Dealing the cards")
heading(right, "Clearing the table")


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
    left,
    350,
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
    right,
    113,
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
    "The 16th card dealt lies face down on top of the face-up 8th card, overlapping it by 30 mm. The cup lifts and pulls the lower card away. It tips one edge of the upper card up, flipping it face up on the felt.",
    666,
)
section(
    right,
    593,
    "Reset for the next hand",
    "An operator checks any mismatch between the deal log and discard count before play resumes. To reload, the operator swaps the shoe, checks its ID and feeds one card into the buffer.",
    666,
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
    "What remains to test",
    f"The model starts with one card ready, then includes feeder and arm motion with a {best['kg']} kg tool. Test speed, grip on worn cards, camera privacy and scoop clearance on hardware.",
    784,
)
c.showPage()
c.save()
