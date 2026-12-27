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


frame(1, "SYSTEM DESIGN")
text(left, 84, "ASTRA 04-S   /   Automated blackjack dealer", 23, True)
section(
    left,
    114,
    "Overall",
    "One Stäubli TS2-80 SCARA deals to seven players and the dealer, reveals the hidden card and clears the felt. A removable shoe sits on the tabletop. The table needs no feed slot or lift beneath the playing surface.",
    202,
)
section(
    right,
    114,
    "How the cycle works",
    "The feeder prepares the next card while the arm places the current one. Every card arrives at the same pickup point. This lets the robot repeat one pickup motion, even when the dealer needs a card face down.",
    202,
)

top = 216
shot("feed", left, top, width, width * 1050 / 2050)
for label, x, y, tx, ty in [
    ("Eight-deck shoe", 13, 66, 182, 154),
    ("Spring plate", 335, 36, 236, 111),
    ("Feed roller", 18, 341, 228, 277),
    ("Card buffer", 274, 354, 346, 271),
    ("180° turn cassette", 454, 110, 420, 230),
    ("Pickup pocket", 625, 178, 618, 294),
]:
    k = width / 800
    leader(label, left + x * k, top + y * k, left + tx * k, top + ty * k)
text(left, 499, "3D CUTAWAY", 9, True, green)
text(
    116,
    499,
    "The cover is removed to show the dealer’s card halfway through its turn.",
    10,
    False,
    gray,
)
line(514)
section(
    left,
    540,
    "Separating one card",
    "A spring plate presses the face-up stack against the feed roller as the shoe empties. The roller draws the bottom card into a buffer. A thickness sensor checks for two cards travelling together before the shuttle advances. Side guides keep the long edges aligned as the card moves into the cassette.",
    638,
)
section(
    left,
    666,
    "Keeping the hole card private",
    "For a normal deal the cassette stays level. For the dealer’s second card, it rotates 180° inside an opaque cover. The card leaves the cover face down. An orientation check must pass before the arm can pick it up. This keeps the turning mechanism off the wrist and leaves the cup free to handle either face.",
    782,
)
section(
    right,
    540,
    "Controlling each handoff",
    "The proposed Beckhoff PLC runs TwinCAT 3 and receives the destination from the game server. The CS9 controller handles arm motion. The PLC checks the card reader and waits for the cup to clear the pocket before advancing the next card. A camera checks where the previous card landed.",
    638,
)
section(
    right,
    666,
    "Stopping and restarting",
    "A double feed, failed pickup or misplaced card pauses the deal. An operator checks the last confirmed card before resuming. To reload, the operator swaps the shoe, verifies its ID and primes the lane with one card. The next round starts only when the feeder is ready and the discard count matches the previous hand.",
    782,
)
c.showPage()

frame(2, "SCARA END EFFECTOR")
text(left, 84, "One wrist for dealing and collection", 24, True)
text(
    left,
    106,
    "The 04-S simulation shows how the vacuum cup and folding scoop share the robot’s wrist.",
    11,
    False,
    gray,
)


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
    136,
    "wrist",
    "01   Position the cup",
    "The scoop folds up to keep the rollers clear of the cards. The wrist positions the cup over the pickup pocket. A short vertical slide lowers the cup while the rest of the tool stays above the feeder.",
    "Folded scoop",
    14,
    142,
    149,
    48,
)
panel(
    left,
    370,
    "seal",
    "02   Lift and release",
    "The Schmalz SUF 25 cup seals against the card. A vacuum switch confirms the grip before the arm accelerates. The arm carries the card to its seat, lowers it close to the felt and vents the cup.",
    "Vacuum cup",
    230,
    55,
    218,
    134,
)
panel(
    right,
    136,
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
    370,
    "dump",
    "04   Empty the scoop",
    "The arm centres the scoop over the clear discard box. A servo opens the bottom gate so the stack drops together. The gate closes before the next deal. The stack remains visible.",
    "Open gate",
    274,
    142,
    236,
    130,
)

line(589)
section(
    left,
    610,
    "Revealing the dealer’s card",
    "At a full table, card 16 overlaps card 8 by 30 mm. The cup lifts the exposed part of card 8 to roll card 16 face up on the felt. The arm then returns card 8.",
    688,
)
section(
    right,
    610,
    "What the prototype must verify",
    "Test the seal and reveal with worn cards. Check that the scoop clears the raised feeder, that no card stays on the felt and that the hole card stays private.",
    688,
)
rows = list(csv.DictReader((here / "timing.csv").open()))
best = min(
    (r for r in rows if r["seats"] == "1234567"), key=lambda r: int(r["opening_ms"])
)
c.setFillColor(HexColor(ink))
c.roundRect(38, H - 758, width, 76, 8, stroke=0, fill=1)
text(
    52,
    699,
    "FASTEST SIMULATED OPENING DEAL    /    SEVEN PLAYERS AND DEALER",
    9.4,
    True,
    "#62DFBF",
)
for x, value, caption in [
    (52, f"{int(best['opening_ms']) / 1000:.2f} s", "16 cards dealt"),
    (right, best["worst_ms"] + " ms", "Longest release interval"),
]:
    text(x, 733, value, 21, True, "#FFFFFF")
    text(x + 83, 732, caption, 10.3, False, "#D8E9E8")
text(
    38,
    777,
    f"The model assumes a {best['kg']} kg tool and a primed feeder. These times still require hardware testing.",
    10,
    False,
    gray,
)
c.showPage()
c.save()
