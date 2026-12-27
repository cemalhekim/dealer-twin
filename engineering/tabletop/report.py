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
c.setTitle("Astra 04 S | Seven-seat blackjack automation proposal")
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
        38,
        814,
        "STUDIO AUTOMATION     /     SUPPLY AND COMMISSIONING PROPOSAL",
        8,
        True,
        gray,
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


frame(1, "SCOPE OF SUPPLY")
heading("Astra 04 S", " automated blackjack dealer.")
section(
    left,
    112,
    "Our offer",
    "We will install and commission Astra 04 S on one of your existing blackjack tables. One arm deals real cards to any mix of seven seats, reveals the dealer’s hand and clears the felt. Your game server stays in control of play.",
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
text(right, 112, "Timing budgets", 13, True)
text(right + col, 112, "BUDGET  /  LIMIT", 8.5, True, gray, True)
status(135, "Max. opening interval", f"{worst} ms < 650 ms", worst < 650)
status(159, "Shoe change", f"{swap:.2f} s < 30 s", swap < 30)
status(183, "Table cleanup", f"{dump:.2f} s < 5 s", dump < 5)
for y in (119, 143, 167, 191):
    c.setStrokeColor(HexColor(rule))
    c.setLineWidth(0.55)
    c.line(right, H - y, right + col, H - y)
top = 221
text(left, top - 11, "Player view", 13, True, ink)
text(right, top - 11, "Tabletop feeder   /   Cutaway", 13, True, ink)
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
    "Players see their hands around the dealer’s cards. We will align the robot, discard box and card positions to your camera angles and keep the existing felt intact.",
    450,
)
paragraph(
    right,
    404,
    "The eight-deck shoe feeds a fixed pickup pocket. The tabletop unit needs no slot through the felt. The cutaway shows the enclosed card path with its cover removed.",
    450,
)
line(462)
section(
    left,
    484,
    "Your game server calls each play",
    "We will connect the controller to your studio software. It deals in seat order, supplies one card per hit or double and waits for the next authorised action. The dealer’s two cards arrive eighth and sixteenth at a full table.",
    562,
)
section(
    right,
    484,
    "One card per command",
    "A spring plate holds the stack against the feed roller. The roller draws one card into a buffer while the arm delivers the previous card. A thickness sensor blocks double feeds before the next card reaches the pocket.",
    562,
)
section(
    left,
    588,
    "Equipment and integration",
    "We supply the Stäubli TS2-80 arm, CS9 motion controller, Beckhoff controls, vacuum tool, folding scoop and feeder. We will connect your card reader and shuffler interface and calibrate each landing position.",
    665,
)
section(
    right,
    588,
    "Protecting the hidden card",
    "An opaque cover shields the face-up stack and the entire path to the turn cassette. The cassette turns only the dealer’s second card. The feeder releases it into camera view only after a sensor confirms the back faces up.",
    665,
)
line(679)
section(
    left,
    701,
    "Opening pace for seven seats",
    f"Our opening budget covers all 127 seat layouts. With the feeder primed, allow {int(best['opening_ms']) / 1000:.2f} s for 16 cards at a full table. We time the first command to release, then each gap between releases.",
    781,
)
section(
    right,
    701,
    "Cleanup includes unloading",
    f"The arm moves into position during payout. The {dump:.2f} s budget starts on the clear command and ends with all 19 cards in the discard box and the gate closed. The controller checks the count before the next hand.",
    781,
)
c.showPage()
frame(2, "OPERATION AND HANDOVER")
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
    "The wrist carries both tools. A short slide lowers the suction cup to the card. The scoop folds clear of the playing surface, so the arm can deal and collect without a tool change.",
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
    "A vacuum switch confirms the Schmalz SUF 25 cup has a seal before the arm moves. The cup releases the card close to the felt. A camera checks the landing position against the assigned seat.",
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
    "Dealer check and reveal",
    "Your server checks for dealer blackjack using the private card read. On its reveal command, the cup lifts the exposed edge of the face-up card. The 30 mm overlap tips the hidden card face up on the felt.",
    666,
)
section(
    right,
    593,
    "Shoe change service",
    "With your operator and a loaded spare at the table, we budget 2 s to stop, 20 s for the operator to swap shoes, 3 s to verify the ID and restart, and 0.52 s to present the first card.",
    666,
)

line(678)
section(
    left,
    701,
    "Recovery under studio control",
    "A missed pickup, wrong placement or count mismatch pauses play. We log the card ID, seat and last confirmed action. Your authorised supervisor reconciles the table with the log and approves restart.",
    780,
)
section(
    right,
    701,
    "Acceptance and handover",
    "On your table, we will verify all three timing limits, camera privacy and fault recovery with your team. We will deliver the signed test record, train operators and provide service instructions and a spare parts list.",
    780,
)
c.showPage()
c.save()
