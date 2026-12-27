"""Generate the two-page English technical proposal from vector drawings and clock output."""

from pathlib import Path
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.graphics import renderPDF
from svglib.svglib import svg2rlg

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


def art(name, y):
    d = svg2rlg(str(out / (name + ".svg")))
    s = (W - 76) / d.width
    c.saveState()
    c.translate(38, H - y - d.height * s)
    c.scale(s, s)
    renderPDF.draw(d, c, 0, 0)
    c.restoreState()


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
frame(1, "TABLETOP FEEDER")
text(38, 85, "One arm deals and clears the table", 27, True)
assert (
    body(
        38,
        110,
        width,
        "ASTRA 04-S feeds cards from a removable eight-deck shoe above the felt. A Stäubli TS2-80 SCARA serves seven players and the dealer without a slot through the table.",
        12,
        16,
    )
    < 140
)
shot("feed", 38, 146, width, width * 1050 / 2050)
text(38, 430, "3D CUTAWAY", 9, True, green)
text(
    115,
    430,
    "The covers are removed to show the turn cassette midway through a flip.",
    10,
    False,
    gray,
)
text(38, 465, "How the dealer’s card stays hidden", 16, True)
assert (
    body(
        38,
        486,
        width,
        "A spring presses the face-up stack against a bottom roller. A thickness sensor checks for a double feed before the shuttle advances each card. Ordinary cards pass straight through. Only the dealer’s hole card turns 180° inside the opaque cassette before sliding out to the pickup pocket.",
        11.2,
        14.7,
    )
    < 551
)
art("feeder", 559)
c.showPage()

frame(2, "SCARA END EFFECTOR")
text(38, 85, "From pickup to discard", 27, True)
text(
    38,
    109,
    "Four frames from the ASTRA 04-S simulation show the same tool dealing and collecting cards.",
    11,
    False,
    gray,
)


def panel(i, name, title, desc):
    w = (width - 15) / 2
    x = 38 + ((i - 1) % 2) * (w + 15)
    y = 130 + ((i - 1) // 2) * 229
    shot(name, x, y, w, w * 680 / 1250)
    text(x, y + 156, f"0{i}", 11, True, green)
    text(x + 23, y + 156, title, 12.5, True)
    assert body(x, y + 173, w, desc, 10.45, 13.2) < y + 220


panel(
    1,
    "wrist",
    "One wrist, two tools",
    "The orange rollers fold up while the vacuum cup deals. The robot can switch to collection without returning to a tool rack.",
)
panel(
    2,
    "seal",
    "A single point of contact",
    "The Schmalz SUF 25 cup seals against the card. A vacuum switch confirms pickup before the arm moves. Venting releases the card.",
)
panel(
    3,
    "sweep",
    "Rollers draw cards in",
    "After payout, the scoop lowers to the felt. Its flexible lip guides cards under the powered rollers. A spring plate holds the stack.",
)
panel(
    4,
    "dump",
    "The base opens",
    "Above the clear discard box, a servo opens the floor of the scoop. The stack drops out together. A count mismatch blocks the next deal.",
)
line(581)
text(38, 604, "Dealer reveal", 13, True)
assert (
    body(
        38,
        622,
        width,
        "With seven players, card 16 lands face down across part of card 8. At reveal, the cup lifts the exposed edge of card 8 to turn card 16 face up on the felt.",
        10.9,
        14,
    )
    < 648
)
rows = list(csv.DictReader((here / "timing.csv").open()))
best = min(
    (r for r in rows if r["seats"] == "1234567"), key=lambda r: int(r["opening_ms"])
)
c.setFillColor(HexColor(ink))
c.roundRect(38, H - 758, width, 98, 9, stroke=0, fill=1)
text(
    53,
    681,
    "FASTEST SIMULATED OPENING DEAL    /    SEVEN PLAYERS AND DEALER",
    9.6,
    True,
    "#62DFBF",
)
for x, value, caption in [
    (53, f"{int(best['opening_ms']) / 1000:.2f} s", "Time to deal all 16 cards"),
    (307, best["worst_ms"] + " ms", "Longest gap between releases"),
]:
    text(x, 716, value, 26, True, "#FFFFFF")
    text(x, 739, caption, 10.8, False, "#D8E9E8")
assert (
    body(
        38,
        776,
        width,
        f"Model assumptions include a {best['kg']} kg tool and a primed feeder. Hardware testing is still required.",
        10,
        12,
    )
    < 790
)
c.showPage()
c.save()
