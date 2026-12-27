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


def chapter(y, title, s):
    text(38, y, title, 13, True)
    return body(38, y + 17, W - 76, s, 10.8, 14.4)


frame(1, "SYSTEM DESIGN")
text(38, 86, "One arm deals and clears the table", 27, True)
body(
    38,
    111,
    W - 76,
    "ASTRA 04-S keeps the card supply on the tabletop. A removable shoe feeds a fixed pickup pocket while the robot places the previous card. The table needs no feed slot or under-table lift.",
    12,
    16,
)
art("feeder", 152)
assert (
    chapter(
        399,
        "A protected path from shoe to cup",
        "The proposed spring-loaded shoe holds eight decks. A feed roller separates the bottom card. A thickness sensor checks for doubles before a shuttle advances the card through a covered lane. With face-up stock, ordinary cards pass straight through. Only the dealer’s hole card turns 180° inside the opaque cassette before sliding out to the pickup pocket.",
    )
    < 485
)
art("layout", 477)
text(38, 690, "Deal and reveal", 13, True)
text(309, 690, "Collect and reset", 13, True)
for x, s in [
    (
        38,
        "With seven players, card 8 is the dealer’s upcard. Card 16 lands face down across it. After player decisions, the cup lifts the exposed edge of card 8 to turn card 16 on the felt. The arm then returns card 8 and deals any dealer draws.",
    ),
    (
        309,
        "During payout the arm moves to its start point. A folding scoop guides cards under three powered rollers. A spring plate retains them until the bottom gate opens over a clear discard box. A count mismatch blocks the next round.",
    ),
]:
    print("end", body(x, 709, 248, s, 10.6, 13.8))
c.showPage()
frame(2, "ENGINEERING EVIDENCE")
text(38, 86, "How fast must the feeder be?", 27, True)
body(
    38,
    111,
    W - 76,
    "We modelled all 127 non-empty combinations of seven seats. With a 380 ms refill, the slowest opening interval was 640 ms. Just 20 ms more refill time put nine layouts over the limit.",
    12,
    16,
)
rows = list(csv.DictReader((here / "timing.csv").open()))


def case(feed, seal=20):
    r = [
        v
        for v in rows
        if float(v["kg"]) == 2.5
        and int(v["replenish_ms"]) == feed
        and int(v["seal_ms"]) == seal
    ]
    assert len(r) == 127
    return [
        f"{feed} ms",
        f"{seal} / {r[0]['vent_ms']} ms",
        f"{max(int(v['worst_ms']) for v in r)} ms",
        f"{int(r[-1]['opening_ms']) / 1000:.3f} s",
        f"{sum(int(v['worst_ms']) >= 650 for v in r)} / 127",
    ]


for i, row in enumerate(
    [
        ["Refill", "Seal / vent", "Worst interval", "First 16", "Misses"],
        case(380),
        case(400),
        case(450),
        case(380, 40),
    ]
):
    y = 153 + i * 25
    c.setFillColor(
        HexColor(
            ink
            if i == 0
            else light
            if i == 1
            else "#F6F8F8"
            if i % 2 == 0
            else "#FFFFFF"
        )
    )
    c.rect(38, H - y - 25, W - 76, 25, stroke=0, fill=1)
    for j, (x, s) in enumerate(zip([49, 132, 241, 373, 469], row)):
        text(
            x,
            y + 16.5,
            s,
            10.3,
            i < 2 or j == 4,
            "#FFFFFF" if not i else green if i == 1 else orange if j == 4 else ink,
        )
body(
    38,
    295,
    W - 76,
    "Refill runs from the end of one feed stroke until the next card is ready to advance. Timing starts with the lane primed. We measure command to first release, then release to release. Misses count layouts with any interval of 650 ms or longer. First 16 uses all seven seats. Cold start and card settling are excluded.",
    9.6,
    12.7,
)
line(338)
text(38, 362, "Hardware and control", 16, True)
for x, title, s in [
    (
        38,
        "Commercial components",
        "A Stäubli TS2-80 SCARA with CS9 control carries a Schmalz SUF 25 cup and a retractable scoop. The robot adjusts for the raised lane. A short local Z slide makes contact with the card.",
    ),
    (
        309,
        "Custom components",
        "The tabletop feeder combines a removable shoe, shuttle, enclosed cassette and pickup pocket. The scoop uses a flexible lip, spring plate and servo gate. A guarded rear frame supports the robot.",
    ),
]:
    text(x, 384, title, 11, True, green)
    print("parts", body(x, 401, 248, s, 10.6, 13.8))
print(
    "safety",
    body(
        38,
        483,
        W - 76,
        "Our proposed TwinCAT 3 software on a Beckhoff PLC accepts seat and action commands from the game server. It checks the reader, orientation sensor and vacuum switch before transfer. A camera confirms placement. A mismatch stops play for authorised recovery. Split hands and the studio interface still require integration.",
        10.7,
        14,
    ),
)
line(548)
text(38, 572, "What the prototype must prove", 16, True)
for y, key, desc in [
    (
        596,
        "01   Feed",
        "Time the complete path with new and worn cards. Verify single-card separation, hole-card privacy from every camera and the 380 ms refill budget. Weigh the loaded tool and check clearance over the feeder.",
    ),
    (
        647,
        "02   Clear",
        "The earlier 04-S simulation cleared and unloaded 19 cards in 4.74 s from a staged start. Repeat with the raised feeder, including a 33-card stress test. Target under 5 s with no missing or damaged cards.",
    ),
    (
        698,
        "03   Reload",
        "An operator swaps the empty shoe for a sealed spare. Verify its ID, reconcile the count and prime the lane. Time the entire intervention against the 30 s target. This has not yet been measured.",
    ),
]:
    text(38, y, key, 11, True, green)
    print("gate", body(124, y, 433, desc, 10.4, 13.5))
line(742)
assert (
    body(
        38,
        758,
        W - 76,
        "The timing model assumes a 2.5 kg tool, a 130 ms index stroke, a 160 ms optional turn and estimated torque limits. Earlier contact studies used MuJoCo. The redesigned cell has not been tested on hardware.",
        9.5,
        12,
    )
    <= 784
)
c.showPage()
c.save()
