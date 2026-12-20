"""EOAT interface layout, mm. Run with CadQuery, supply manufacturer's files as arguments."""

import json
import math
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from physics.passive import LEAD, RISE, profile

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
asm = cq.Assembly(name="ASTRA")
meshes = []
parts = []
silver, ink, brass, blue, red, cyan, white = (
    "a8b7c8",
    "283545",
    "be9153",
    "465463",
    "c4484d",
    "347891",
    "fff7dc",
)


def add(k, title, shape, color=silver, group="base", kind="Ölçü zarfı"):
    def clear(tool):
        nonlocal shape
        shape = shape.cut(tool)

    if title in ("Taşıyıcı", "Z flanşı"):
        clear(box((80, 0, 20), (18, 15, 38)))
        for side in (-1, 1):
            clear(box((56, side * 23.5, 20), (26, 10, 25)))
    if title == "Sol yan taşıyıcı":
        for n, u in parts:
            if n.startswith("S3") and meshes[int(n[-3:]) - 1]["name"] == "Huni":
                clear(u)
    if title == "Huni":
        for x, z in [(-177, -54), (-163, -61)]:
            clear(cyl((x, 0, z), 2.3, 190, "y"))
        clear(cyl((-182, 0, -64), 3, 190, "y"))
        clear(cyl((-182, 69, -64), 6.2, 8, "y"))
        clear(box((-164, 0, -61), (40, 112, 8)))
    if title == "Kapak kolu":
        clear(cyl((-163, 0, -61), 2.2, 150, "y"))
        clear(cyl((-182, 0, -64), 2.5, 160, "y"))
    if title == "Rampa":
        clear(cyl((-182, 0, -64), 2.8, 170, "y"))
        for sy in (-54, 54):
            clear(box((-182, sy, -63), (8, 5, 12)))
    if title == "Y konsolu":
        for y in (54, 123, 150):
            for x in (-17, 17):
                clear(cyl((x, y, 18), 3, 12))
    if title == "MGN7 ray":
        x = shape.Center().x
        for y in (59, 74, 89, 104, 119):
            clear(cyl((x, y, 1.5), 1.25, 8))
            clear(cyl((x, y, 0), 2.1, 2.4))
    name = k + "-" + str(len(parts) + 1).zfill(3)
    parts.append((name, shape))
    asm.add(
        shape,
        name=name,
        color=cq.Color(*[int(color[n : n + 2], 16) / 255 for n in (0, 2, 4)]),
    )
    vs, ts = shape.tessellate(0.12, 0.25)
    meshes.append(
        {
            "id": k,
            "name": title,
            "group": group,
            "kind": kind,
            "color": "#" + color,
            "v": [round(x, 3) for v in vs for x in v.toTuple()],
            "i": [x for tri in ts for x in tri],
        }
    )


def box(p, d, r=0):
    a = cq.Workplane().box(*d)
    if r:
        a = a.edges().fillet(r)
    return a.val().translate(p)


def cyl(p, r, h, axis="z", bore=0):
    v = cq.Vector(*{"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis])

    def rod(r, h):
        return cq.Solid.makeCylinder(r, h, cq.Vector(*p) - v * h * 0.5, v)

    return rod(r, h).cut(rod(bore, h + 2)) if bore else rod(r, h)


def beam(p, q, r):
    a = cq.Vector(*p)
    v = cq.Vector(*q) - a
    return cq.Solid.makeCylinder(r, v.Length, a, v.normalized())


def belt(x, y, z, X, Z, r, w, group):
    import math

    a = math.atan2(Z - z, X - x)
    for i in [-1, 1]:
        dx, dz = -i * r * math.sin(a), i * r * math.cos(a)
        add(
            "B1",
            "Kayış kolu",
            box((0, 0, 0), (math.hypot(X - x, Z - z), w, 1))
            .rotate((0, 0, 0), (0, 1, 0), -math.degrees(a))
            .translate(((X + x) / 2 + dx, y, (Z + z) / 2 + dz)),
            ink,
            group,
        )
    for u, v in [(x, z), (X, Z)]:
        add(
            "B1",
            "Kasnak",
            cyl(
                (u, y, v),
                r - 0.5,
                w + 1,
                "y",
                5 if u == -100 else (1 if v == -21.15 else 2.5),
            ),
            brass,
            group,
        )


oem = "Üretici STEP"
rfq = "OEM teklif"
drawing = "Üretici çiziminden modellenmiş"
metal = "c0c6c9"
rubber = "272c35"
pcb = "185246"


def compound(seq):
    return cq.Compound.makeCompound(seq)


def axisMotor(x, y, z, side, short=False):
    key, grp = ("R3", group) if short else ("R1", "slide")
    L = 14 if short else 17

    def pos(t):
        return (x, y + side * t, z)

    def disk(t, r, h, b=0):
        return cyl(pos(t), r, h, "y", b)

    def piece(n, sh, c):
        add(key, n, sh, c, grp, drawing)

    bores = [
        cyl((x + 9 * math.sin(a), y + side * 1.5, z + 9 * math.cos(a)), 1, 4, "y")
        for a in (0, 2.0944, -2.0944)
    ]
    face = disk(1.5, 11, 3, 1)
    for h in bores:
        face = face.cut(h)
    piece("ECX FLAT 22 " + ("S" if short else "L") + " • M2 × 3", face, metal)
    piece("Ø8 merkezleme", disk(-0.85, 4, 1.7, 1), silver)
    piece("Ø2 çıkış mili", disk(-3.5, 1, 13), metal)
    piece("PCB • Hall", disk(3.65, 10, 1.3), pcb)
    can = disk((4.3 + L - 0.6) / 2, 10.9, L - 4.9)
    piece("Rotor çanı", can, rubber)
    piece("Denge halkası", disk(L - 0.30, 10.4, 0.6, 3), silver)
    piece("Merkez", disk(L - 0.3, 3, 0.6), ink)
    # PCB exits downwards on the drive and upwards on the roller motors.
    dz = 1 if short else -1
    piece(
        "Hall bağlantısı",
        box((x, y + side * 3.65, z + dz * 12.7), (15, 1.3, 5.4), 0.15),
        pcb,
    )
    piece(
        "Faz soketi",
        box((x, y + side * 7.7, z + dz * 13.4), (12, 6.8, 4.2), 0.4),
        "e7e6dc",
    )
    for j, c in enumerate(["262932", "c28037", "814241"]):
        piece(
            "Faz kablosu",
            cyl((x + (j - 1) * 2.8, y + side * 14.55, z + dz * 13.4), 0.7, 6.9, "y"),
            c,
        )


def fastener(x, y, z, axis="z", r=1.8):
    sh = cyl((x, y, z), r, 1.2, axis)
    recess = (
        cq.Workplane("XY" if axis == "z" else "XZ")
        .polygon(6, r)
        .extrude(2, both=True)
        .val()
        .translate((x, y, z))
    )
    return sh.cut(recess)


def loadfile(filename):
    return cq.importers.importStep(str(Path("out/oem") / filename)).val().Solids()


# Main carrier and wrist
plate = box((-7, 0, 18.5), (186, 86, 5), 2).cut(cyl((56, 0, 18), 20, 20))
for x in [-20, 20]:
    for y in [-20, 20]:
        plate = plate.cut(cyl((x, y, 18), 2.3, 20))
        add("H1", "M4", fastener(x, y, 21.6, r=3.5), ink)
add("F1", "Taşıyıcı", plate, silver, "base", rfq)
add("F1", "Bilek adaptörü", cyl((0, 0, 26), 24, 10, "z", 11), ink, "base", rfq)
add("F1", "Y konsolu", box((0, 112, 18.5), (68, 138, 5), 2), silver, "base", rfq)
for x in (-27, 27):
    add("F1", "Konsol bağı", box((x, 82, 24), (9, 112, 6), 1), ink, "base", rfq)
    add("F1", "Ray mesnedi", box((x, 89, 10), (10, 82, 12), 1), silver, "base", rfq)
    add("L2", "MGN7 ray", box((x, 89, 1.5), (7, 80, 5)), ink, "base")
    add("L2", "MGN7C araba", box((x, 81, -3.5), (17, 23, 5), 1), blue, "slide")
add("F2", "Servo köprüsü", box((0, 81, -8), (70, 22, 4), 1), silver, "slide", rfq)
add("F2", "Arka bağlantı", box((0, 103, -21.15), (34, 6, 36), 1), silver, "slide", rfq)
# OEM envelope at mid-stroke. Separate flange and stator at the exposed
# neck, extended by 6 mm for the inserted pose. No guessed winding internals.
motor = cq.importers.importStep(sys.argv[2]).val()
front = motor.intersect(box((0, 3.175, 0), (50, 6.35, 50)))
rear = motor.intersect(box((0, 36.002, 0), (50, 40, 50)))
add(
    "L1",
    "LVCM 038 • itici flanş",
    front.translate((0, 106, -21.15)),
    metal,
    "slide",
    "Üretici STEP • bölünmüş",
)
add(
    "L1",
    "LVCM 038 • gövde",
    rear.translate((0, 112, -21.15)),
    blue,
    "base",
    "Üretici STEP • bölünmüş",
)
add(
    "L1",
    "Bobin kovanı",
    cyl((0, 120.176, -21.15), 15.494, 15.652, "y"),
    metal,
    "base",
    "Strok zarfı",
)
add(
    "F1",
    "Sabit motor flanşı",
    box((0, 169.102, -12.075), (46, 6, 56.15), 1),
    silver,
    "base",
    rfq,
)
axisMotor(0, 70, -21.15, 1)
add(
    "F2", "Motor arka mesnedi", box((0, 94, -21.15), (21, 12, 22), 1), ink, "slide", rfq
)
for side in [-1, 1]:
    add(
        "F2",
        "Motor kulağı",
        box((side * 12.25, 69, -21.15), (5, 2, 12), 0.4),
        silver,
        "slide",
        rfq,
    )
    add(
        "H1",
        "M2 • tespit",
        fastener(side * 7.794, 69.4, -25.65, "y", 1.3),
        metal,
        "slide",
    )
add(
    "F2",
    "Ön flanş",
    cyl((0, 68.85, -21.15), 9.75, 2.3, "y", 6.1)
    .cut(cyl((7.794, 69, -25.65), 1.35, 5, "y"))
    .cut(cyl((-7.794, 69, -25.65), 1.35, 5, "y")),
    silver,
    "slide",
    rfq,
)
for x in (-14, 14):
    add(
        "F2",
        "Rulman desteği",
        box((x, 76, -36.5), (5, 12, 53), 1),
        silver,
        "slide",
        rfq,
    )
add(
    "F2",
    "Mil yatağı",
    box((0, 76, -61.15), (23, 12, 15), 1).cut(cyl((0, 76, -61.15), 5.5, 20, "y")),
    ink,
    "slide",
    rfq,
)
for y in (72, 80):
    add("R2", "685 rulman", cyl((0, y, -61.15), 5.5, 4, "y", 2.5), silver, "slide")
add("R2", "Tahrik mili", cyl((0, 71, -61.15), 2.5, 28, "y"), ink, "spin")
belt(0, 64, -61.15, 0, -21.15, 6.366, 6, "slide")
# OEM optical scale and top-exit readhead selected from the manufacturer's
# reference assembly, excluding both the alternative head and the cable space.
rcdm = loadfile("rcdm.step")


def radial(sh):
    return (
        sh.translate((-17.15, -10.25, -45.2))
        .rotate((0, 0, 0), (1, 0, 0), 90)
        .translate((0, 59, -21.15))
    )


add("E1", "RCDM • Ø30", radial(rcdm[2]), brass, "slide", oem)
add("E1", "ATOM DX • 20 µm", radial(rcdm[3]), ink, "slide", oem)
add("F2", "Disk adaptörü", cyl((0, 59.5, -21.15), 4, 1, "y"), metal, "slide", rfq)
add(
    "F2",
    "Okuma kafası braketi",
    box((14, 49, -10.25), (5, 5, 1.3), 0.4),
    silver,
    "slide",
    rfq,
)
add("F2", "Kafa konsolu", box((14, 59, -7.8), (5, 22, 3.6), 0.5), ink, "slide", rfq)
rt = loadfile("rtlf--109965")
for idx in (3, 4, 6):
    sh = rt[idx].translate((33.57, -73.75, -47.09)).rotate((0, 0, 0), (0, 1, 0), 90)
    add(
        "E2",
        "ATOM DX • Y" if idx == 6 else "RTLF • Y",
        sh.translate((38, 81, 1)),
        ink if idx == 6 else brass,
        "slide" if idx == 6 else "base",
        oem,
    )
    sh = sh.rotate((0, 0, 0), (1, 0, 0), 90)
    add(
        "E2",
        "ATOM DX • Z" if idx == 6 else "RTLF • Z",
        sh.translate((83, 0, 6 if idx == 6 else 52)),
        ink if idx == 6 else brass,
        "pad" if idx == 6 else "vac",
        oem,
    )
add("F2", "Y cetvel mesnedi", box((36.95, 57, 1), (2, 100, 13), 0.3), ink, "base", rfq)
add("F3", "Ø5 göbek", cyl((0, 56, -61.15), 8, 4, "y", 2.5), ink, "spin", rfq)
add("F3", "Mil tespit ucu", cyl((0, 55.5, -61.15), 2.5, 3, "y"), metal, "spin", rfq)


# Static STEP shows a 0.30 mm card between parallel contact lands.
# Independent guided shoes slide on two posts against passive springs.
def shoe(a, b, sgn):
    def yz(u, h):
        return (34 + u, -61.15 + sgn * (0.15 + h))

    w = (
        cq.Workplane("YZ")
        .moveTo(*yz(0, RISE + a))
        .threePointArc(yz(LEAD / 2, profile(LEAD / 2) + a), yz(LEAD, a))
        .lineTo(*yz(16, a))
        .lineTo(*yz(16, b))
        .lineTo(*yz(LEAD, b))
        .threePointArc(yz(LEAD / 2, profile(LEAD / 2) + b), yz(0, RISE + b))
        .close()
    )
    return w.extrude(11, both=True).val()


for sign, label in [(1, "Üst"), (-1, "Alt")]:
    add("J1", label + " • düz silikon", shoe(0, 0.3, sign), "363d42", "spin", rfq)
    blade = shoe(0.30, 1.20, sign)
    for x in (-8, 8):
        blade = blade.cut(cyl((x, 47, -61.15), 0.88, 10))
    add("F3", label + " • pasif pabuç", blade, metal, "spin", rfq)
    add(
        "F3",
        label + " • yay köprüsü",
        box((0, 50.5, -61.15 + sign * 6.6), (21, 9, 1.2), 0.35).cut(
            box((0, 55, -61.15), (18, 2, 20))
        ),
        ink,
        "spin",
        rfq,
    )
    for x in (-8, 8):
        add(
            "J3",
            label + " • kılavuz pim",
            cyl((x, 47, -61.15 + sign * 3.25), 0.72, 5.50),
            silver,
            "spin",
            rfq,
        )
        helix = cq.Wire.makeHelix(1.08, 4.32, 1.42)
        coil = (
            cq.Workplane("XZ")
            .center(1.42, 0)
            .circle(0.16)
            .sweep(helix, isFrenet=True)
            .val()
        )
        add(
            "J3",
            label + " • baskı yayı",
            coil.translate((x, 47, -61.15 + (1.515 if sign > 0 else -5.835))),
            brass,
            "spin",
            rfq,
        )
        add(
            "F3",
            label + " • ayar vidası",
            fastener(x, 47, -61.15 + sign * 7.8, r=1.45),
            silver,
            "spin",
            rfq,
        )
for x in (-9.3, 9.3):
    add(
        "F3", "Arka çatal", box((x, 52, -61.15), (2.4, 4, 12), 0.4), silver, "spin", rfq
    )
add(
    "F3", "Taşıyıcı bağ", box((0, 52.4, -61.15), (16.2, 3.2, 10), 0.5), ink, "spin", rfq
)
add(
    "REF",
    "Kart • 63 × 88",
    box((0, 0, -61.15), (63, 88, 0.30), 0.14),
    white,
    "card",
    "Referans",
)
# Vacuum axis
# H2W 30-0769 Rev A. 28 x 38.1 x 95.3 mm open-frame actuator.
# Origin at the plate face. Internal pole spaces estimated from the elevation.
for sign in [-1, 1]:
    shoeZ = box((56 + sign * 11.25, 0, 68.65), (5.5, 38.1, 83.3), 0.45)
    for y in [-7, 7]:
        for z in [49.6, 87.7]:
            shoeZ = shoeZ.cut(cyl((56 + sign * 11.25, y, z), 1.42, 8, "x"))
    add("Z1", "NCC20-15-027-1RC • kutup", shoeZ, ink, "vac", drawing)
    add(
        "Z1",
        "Mıknatıs",
        box((56 + sign * 7.1, 0, 68.65), (2.8, 34, 81), 0.25),
        metal,
        "vac",
        drawing,
    )
    cap = box((56, 0, 68.65 + sign * 44.65), (28, 38.1, 6), 0.55)
    for x in [-6.35, 6.35]:
        for y in [-10.9, 10.9]:
            cap = cap.cut(cyl((56 + x, y, 68.65 + sign * 44.65), 1.4, 8))
    add("Z1", " uç plakası", cap, metal, "vac", drawing)
    add(
        "Z1",
        "Bobin yanağı",
        box((56, sign * 20.8, 58.05), (11, 4, 25.4), 0.6),
        rubber,
        "pad",
        drawing,
    )
    add(
        "F4",
        "Çift kol",
        box((56, sign * 24.3, 19.975), (8, 3, 101.55), 0.45),
        silver,
        "pad",
        rfq,
    )
    for z in (50.45, 65.65):
        add("H1", "Kızak vidası", fastener(56, sign * 26.4, z, "y"), metal, "pad")
add(
    "Z1",
    "Hareketli bobin",
    box((56, 0, 58.05), (9, 37.6, 25.4), 0.6),
    brass,
    "pad",
    drawing,
)
add("F4", "Alt travers", box((56, 0, -33.3), (14, 54, 5), 0.8), silver, "pad", rfq)
add("F4", "Z traversi", box((18.5, 0, -33.3), (61, 16, 5), 1), silver, "pad", rfq)
add("F4", "Kızak kolu", box((68.5, 0, -33.3), (11, 12, 5), 0.5), silver, "pad", rfq)
# SUF25 revolved sealing lip and hexagonal SC 040.
cup = (
    cq.Workplane("XZ")
    .polyline(
        [
            (2.05, -48.9),
            (8, -48.9),
            (8, -52.5),
            (9.1, -54.4),
            (12.5, -57.5),
            (14.1, -61),
            (12.5, -61),
            (11, -58.5),
            (6, -55),
            (2.05, -55),
        ]
    )
    .close()
    .revolve()
    .val()
)
add("V1", "SUF 25 • SI 55", cup, "a84937", "pad", drawing)
add(
    "V1",
    "SC 040 • G1/8 IG",
    cq.Workplane("XY")
    .polygon(6, 16.1658)
    .extrude(13.1)
    .val()
    .translate((0, 0, -48.9))
    .cut(cyl((0, 0, -42), 2.05, 17)),
    metal,
    "pad",
    drawing,
)
add("V3", "G1/8 • Ø4", cyl((0, 0, -26.8), 5, 8), brass, "pad")
# SCPMc body, three Ø4 ports and M8 plug. Functional geometry is external.
add(
    "V2",
    "SCPMc 07 • Venturi",
    box((-55, 0, 35), (12, 76.5, 28), 0.8),
    ink,
    "vac",
    drawing,
)
add(
    "V2",
    "Valf adası",
    box((-55, -2, 67.65), (12, 49, 37.3), 0.65),
    blue,
    "vac",
    drawing,
)
add(
    "V2",
    "Gösterge çerçevesi",
    box((-55, -2, 87.5), (11, 46, 2.4), 0.45),
    rubber,
    "vac",
    drawing,
)
add("V2", "LED", box((-55, 5, 88.95), (9, 18, 0.5), 0.2), "2b7774", "vac", drawing)
for y in (-16, -10):
    add("V2", "Ayar tuşu", cyl((-55, y, 89.1), 2, 0.8), silver, "vac", drawing)
for y in (-31, 31):
    add("V2", "Geçme rakor", cyl((-55, y, 53), 4.5, 8, "z", 2), metal, "vac", drawing)
    add(
        "V2",
        "Kilit halkası",
        cyl((-55, y, 57.75), 4.4, 1.5, "z", 2),
        "3986af",
        "vac",
        drawing,
    )
add("V2", "M8 • 6 pin", cyl((-55, 44, 36), 4, 11.5, "y"), silver, "vac", drawing)
add("V4", "Vakum sensörü", box((-76, 6, 36), (30, 30, 30), 1), blue, "vac")
add("V4", "Basınç ekranı", box((-76, -9.6, 36), (26, 1.2, 18), 0.35), rubber, "vac")


# Flexible route schematic. End fitting through utility port in frame.
def tube(coords, r):
    spine = cq.Edge.makeSpline([cq.Vector(*p) for p in coords])
    return (
        cq.Workplane(cq.Plane(origin=coords[0], normal=spine.tangentAt(0)))
        .circle(r)
        .sweep(cq.Workplane(obj=spine), isFrenet=False)
        .val()
    )


add(
    "V3",
    "Vakum döngüsü",
    tube(
        [
            (0, 0, -22.8),
            (0, 0, -16),
            (-18, -16, -7),
            (-52, -53, 8),
            (-55, -77, 44),
            (-55, -64, 78),
            (-55, -33, 71),
            (-55, -31, 58.5),
        ],
        2,
    ),
    cyan,
    "vac",
    "Şematik",
)
add(
    "V3",
    "Besleme",
    tube(
        [(-55, 31, 58.5), (-55, 34, 72), (-45, 40, 89), (-15, 31, 105), (-9, 18, 134)],
        2,
    ),
    ink,
    "vac",
    "Şematik",
)
add("L2", "Z rayı", box((78, 0, 20), (5, 7, 94)), silver, "vac")
add("L2", "Z araba", box((73, 0, -19.3), (5, 17, 23)), blue, "pad")


# Two independent drives. Both transmit via the hinge line, one through
# the stub and the other through a second belt to the tray.
ak = cq.importers.importStep(sys.argv[3]).val()
ak = ak.translate(ak.BoundingBox().center * -1)
add(
    "F1",
    "Z cetvel desteği",
    box((81.735, 0, 21.5), (2.47, 10, 99.5), 0.35),
    silver,
    "vac",
    rfq,
)
add("F4", "Z okuyucu kolu", box((88, 0, -11), (7, 8, 13.5), 0.6), ink, "pad", rfq)
add(
    "F4", "Z okuyucu tabanı", box((88, 0, -24.275), (7, 8, 13.05), 0.6), ink, "pad", rfq
)
add("F4", "Z okuyucu mesnedi", box((83, 0, -33.3), (18, 9, 5), 0.6), silver, "pad", rfq)
add(
    "F2",
    "Y okuyucu pedi",
    box((43, 81, -5.911), (7, 13, 1.128), 0.25),
    ink,
    "slide",
    rfq,
)
add(
    "F2",
    "Y okuyucu bağı",
    box((41, 81, -8.25), (12, 13, 3.55), 0.45),
    silver,
    "slide",
    rfq,
)

add("F1", "Menteşe traversi", box((-84, 0, 9), (8, 183, 14), 1), silver, "base", rfq)
for side in [-1, 1]:
    add(
        "S1",
        "AK60-6 • " + ("kapak" if side > 0 else "süpürge"),
        ak.rotate((0, 0, 0), (1, 0, 0), -side * 90).translate((-100, side * 120, 15)),
        ink,
        "scoop",
        oem,
    )
    add(
        "F1",
        "Motor kulağı",
        box((-100, side * 95, 10), (58, 7, 60), 2).cut(
            cyl((-100, side * 95, 15), 11, 10, "y")
        ),
        silver,
        "base",
        rfq,
    )
    add(
        "F1",
        "Menteşe askısı",
        box((-98, side * 76, -22), (20, 6, 56), 2).cut(
            cyl((-100, side * 76, -45), 5, 12, "y")
        ),
        silver,
        "base",
        rfq,
    )
    add("S2", "Menteşe mili", cyl((-100, side * 68, -45), 5, 46, "y"), silver, "scoop")
    add("S2", "Çıkış mili", cyl((-100, side * 90, 15), 5, 17, "y"), silver, "scoop")
    belt(-100, side * 85, 15, -100, -45, 10, 9, "scoop")
belt(-100, 69, -45, -182, -64, 6, 6, "scoop")
add("S2", "Kapak mili", cyl((-182, 62, -64), 2.5, 20, "y"), silver, "scoop")
add(
    "S3",
    "Servolu alt tabla",
    box((-127, 0, -55.7), (47, 94, 4), 1.8),
    silver,
    "gate",
    rfq,
)
add(
    "S3",
    "Yaylı baskı tablası",
    box((-127, 0, -52), (43, 86, 2), 0.9),
    brass,
    "scoop",
    rfq,
)
add("S3", "Köprü", box((-127, 0, -25), (26, 94, 4), 1), ink, "scoop", rfq)
add("J4", "Baskı kaldırma", cyl((-127, 0, -9), 6, 28), blue, "scoop")
add("J4", "İtici", cyl((-127, 0, -39), 2, 24), silver, "scoop")
for x in (-136, -118):
    add("J3", "Baskı yayı", cyl((x, 0, -39), 3, 24, "z", 2.4), silver, "scoop")
for side in [-1, 1]:
    add(
        "S3",
        "Yuvarlatılmış yanak",
        box((-126, side * 49, -41), (60, 4, 36), 1.9).cut(
            cyl((-100, side * 49, -45), 5, 7, "y")
        ),
        silver,
        "scoop",
        rfq,
    )
    add(
        "S3",
        "Huni",
        box((0, 0, 0), (56, 3, 23), 1.45)
        .rotate((0, 0, 0), (0, 0, 1), -side * 29)
        .translate((-181, side * 62.5, -53)),
        silver,
        "scoop",
        rfq,
    )
    add(
        "S3",
        "Kapak kolu",
        box((0, 0, 0), (39, 4, 5), 1.9)
        .rotate((0, 0, 0), (0, 1, 0), -12)
        .translate((-164, side * 54, -60)),
        brass,
        "gate",
        rfq,
    )


def ramp(xz, w):
    return cq.Workplane("XZ").polyline(xz).close().extrude(w / 2, both=True).val()


add(
    "S3",
    "Esnek giriş dudağı",
    ramp([(-222.8, -75), (-209.46, -70.74), (-209.46, -74.7), (-222.8, -75.2)], 150),
    silver,
    "scoop",
    rfq,
)
add(
    "S3",
    "Rampa",
    ramp([(-209.46, -70.74), (-182, -62), (-182, -66), (-209.46, -74.7)], 120),
    silver,
    "scoop",
    rfq,
)
add(
    "S3",
    "Açılır taban",
    ramp([(-182, -62), (-170, -58.1), (-170, -62.1), (-182, -66)], 102),
    silver,
    "gate",
    rfq,
)
add(
    "S3",
    "Oturak girişi",
    ramp([(-157, -54.4), (-150.5, -53.7), (-150.5, -57.7), (-157, -58.4)], 94),
    silver,
    "gate",
    rfq,
)
for x, z, r, w, s in [
    (-211, -59.2, 11, 140, -1),
    (-177, -54, 6, 100, 1),
    (-163, -61, 6, 80, -1),
]:
    group = "gate" if x == -163 else "scoop"
    add("S4", "PU rulo", cyl((x, 0, z), r, w, "y", 2), brass, group, rfq)
    add("S5", "Rulo mili", cyl((x, 0, z), 2, 160, "y"), silver, group)
    axisMotor(x, s * 90, z, s, True)
    add("S5", "Mil kaplini", cyl((x, s * 84, z), 3.7, 8, "y", 1), metal, group, rfq)
    add("S5", "Rulman burcu", cyl((x, -s * 78, z), 3.2, 4, "y", 2), ink, group, rfq)
    add("S3", "Mesnet boynu", box((x, s * 79, z + 14), (12, 4, 6), 1), ink, group, rfq)
    add(
        "S3",
        "Motor braketi",
        box((x, s * 85, z + 5), (18, 8, 24), 2).cut(cyl((x, s * 85, z), 4.1, 10, "y")),
        silver,
        group,
        rfq,
    )
add(
    "S3", "Sol yan taşıyıcı", box((-187, -75, -40), (60, 4, 6), 1), silver, "scoop", rfq
)
add("S3", "Sağ yan taşıyıcı", box((-177, 75, -40), (22, 4, 6), 1), silver, "scoop", rfq)
for x in (-27, 27):
    for y in (37, 91, 129):
        add("H1", "Konsol vidası", fastener(x, y, 27.6), silver)
for y in (-40, 40):
    for x in (-87, -41, 20, 72):
        add("H1", "Plaka vidası", fastener(x, y, 21.6), ink)
# Compact stepped shaft shoulders on the flip pivot.
for y in (68.5, 83):
    add("R2", "Dayama burcu", cyl((0, y, -61.15), 4.6, 2, "y", 2.5), metal, "slide")
asm.export(str(out / "ASTRA.step"))
jaw = cq.Assembly(name="F3")
for meta, (name, sh) in zip(meshes, parts):
    if meta["group"] == "spin" and meta["id"] in ("J1", "J3", "F3"):
        jaw.add(sh, name=name)
jaw.export(str(out / "F3.step"))
(out / "parts.json").write_text(json.dumps(meshes, separators=(",", ":")))
print(len(meshes), "components")
# Report solid overlaps; exclude shell geometry, schematic lines and reference card.
hits = []
bounds = [s.BoundingBox() for n, s in parts]
solid = [bool(s.Solids()) for n, s in parts]
for i, (a, u) in enumerate(parts):
    if not solid[i] or meshes[i]["kind"] in ("Referans", "Şematik"):
        continue
    for j, (b, v) in enumerate(parts[:i]):
        if meshes[j]["kind"] in ("Referans", "Şematik") or not solid[j]:
            continue
        p, q = bounds[i], bounds[j]
        if all(
            min(getattr(p, k + "max"), getattr(q, k + "max"))
            - max(getattr(p, k + "min"), getattr(q, k + "min"))
            > 0.001
            for k in "xyz"
        ):
            vol = u.intersect(v).Volume()
            if vol > 0.1:
                hits.append([a, meshes[i]["name"], b, meshes[j]["name"], round(vol, 2)])
(out / "overlap.json").write_text(json.dumps(hits, ensure_ascii=False, indent=1))
print(len(hits), "overlaps")
