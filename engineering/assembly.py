"""EOAT interface layout, mm. Run with CadQuery, supply manufacturer's files as arguments."""

import json
import sys
from pathlib import Path

import cadquery as cq

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
asm = cq.Assembly(name="ASTRA")
meshes = []
parts = []
silver, ink, brass, blue, red, cyan, white = (
    "a8b7c8",
    "283545",
    "efa752",
    "3075a5",
    "c4484d",
    "36baac",
    "fff7dc",
)


def add(k, title, shape, color=silver, group="base", kind="Ölçü zarfı"):
    def clear(tool):
        nonlocal shape
        shape = shape.cut(tool)

    if title in ("Taşıyıcı", "Z flanşı"):
        clear(box((80, 0, 20), (9.2, 9, 38)))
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
            cyl((u, y, v), r - 0.5, w + 1, "y", 5 if u == -100 else 2.5),
            brass,
            group,
        )


oem = "Üretici STEP"
rfq = "OEM teklif"
# Main carrier and wrist
plate = box((-7, 0, 18.5), (186, 86, 5), 2).cut(cyl((56, 0, 18), 20, 20))
for x in [-20, 20]:
    for y in [-20, 20]:
        plate = plate.cut(cyl((x, y, 18), 2.3, 20))
        add("H1", "M4", cyl((x, y, 24), 3.5, 4), ink)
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
add(
    "L1",
    "LVCM 038 • orta konum geometrisi",
    cq.importers.importStep(sys.argv[2]).val().translate((0, 106, -21.15)),
    blue,
    "base",
    oem,
)
add(
    "F1",
    "Sabit motor flanşı",
    box((0, 163.102, -12.075), (46, 6, 56.15), 1),
    silver,
    "base",
    rfq,
)
add("R1", "ECX FLAT 22 L", cyl((0, 85, -21.15), 11, 30, "y"), ink, "slide")
add("R1", "Motor mili", cyl((0, 65, -21.15), 2.5, 10, "y"), silver, "slide")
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
add("R1", "Enkoder uzantısı", cyl((0, 57, -21.15), 2.5, 6, "y"), silver, "slide")
add("E1", "RCDM ölçüm diski", cyl((0, 55, -21.15), 15, 1, "y", 2.5), brass, "spin")
add("E1", "Optik kafa", box((0, 49, -29), (15, 7, 9), 1), blue, "slide")
add(
    "F2",
    "Okuma kafası braketi",
    box((0, 49, -9.9), (16, 7, 29.2), 1),
    silver,
    "slide",
    rfq,
)
for x in (-1, 1):
    add(
        "E2",
        "Lineer ölçek" if x == 1 else "Kablo kanalı",
        box((x * 33, 90, 9), (2, 72, 8)),
        brass if x == 1 else ink,
    )
add("E2", "Y okuma kafası", box((39.6, 81, 1), (8, 16, 14), 1), blue, "slide")
add("F3", "Çene göbeği", cyl((0, 56, -61.15), 8, 4, "y", 2.5), ink, "spin", rfq)
for sign in [-1, 1]:
    add(
        "F3",
        "Yuvarlatılmış parmak",
        box((0, 44, -61.15 + sign * 1.05), (24, 20, 1.2), 0.55),
        silver,
        "spin",
        rfq,
    )
    add(
        "J1",
        "Silikon temas pedi",
        box((0, 44, -61.15 + sign * 0.30), (23, 19, 0.3), 0.12),
        cyan,
        "spin",
        rfq,
    )
add("J2", "Açma pistonu • kam arayüzü", cyl((-23, 63, -29), 5, 36), blue, "slide")
add("J2", "Kam iticisi", cyl((-23, 63, -52), 2, 10), silver, "slide")
add("F3", "Kam taşıyıcı", box((-23, 73, -24), (13, 10, 28), 0.5), ink, "slide", rfq)
for x in (-8, 8):
    add(
        "J3",
        "Yay",
        cq.Solid.makeCylinder(1.7, 6, (x, 51, -59)).cut(cyl((x, 51, -56), 1.3, 8)),
        brass,
        "spin",
    )
add("F3", "Yay üst bağı", box((0, 52, -52.5), (20, 6, 1), 0.3), ink, "spin", rfq)
add("F3", "Kam çatalı", box((-14, 59, -58), (14, 2, 2), 0.5), silver, "slide", rfq)
add("F3", "İtici köprü", box((-23, 61, -58), (4, 6, 2), 0.5), silver, "slide", rfq)
add(
    "REF",
    "Kart • 63 × 88",
    box((0, 0, -61.15), (63, 88, 0.30), 0.14),
    white,
    "card",
    "Referans",
)
# Vacuum axis
add("Z1", "NCC20-15-027-1RC", cyl((56, 0, 65.65), 19.05, 95.3), blue, "vac")
add("F4", "Z flanşı", cyl((56, 0, 24), 26, 6, "z", 19.05), silver, "vac", rfq)
add("Z1", "Hareketli bobin uzantısı", cyl((56, 0, -6.9), 7, 47.8), ink, "pad")
add("F4", "Z traversi", box((28, 0, -33.3), (80, 16, 5), 1), silver, "pad", rfq)
add("V1", "SUF 25 • G1/8 IG", cyl((0, 0, -45.9), 7, 20.2), brass, "pad")
add("V1", "SUF 25 • SI 55", cq.Solid.makeCone(14.1, 7, 5, (0, 0, -61)), red, "pad")
add("V3", "G1/8 • Ø4", cyl((0, 0, -26.8), 5, 8), brass, "pad")
add("V2", "SCPMc 07", box((-55, 0, 53.65), (12, 76.5, 65.3), 1), ink, "vac")
add("V4", "Vakum sensörü", box((-76, 6, 36), (30, 30, 30), 1), blue, "vac")
for y in (-31, 31):
    add("V3", "Ø4 port", cyl((-55, y, 90), 4, 7.4), brass, "vac")
# Flexible route schematic. End fitting through utility port in frame.
for p, q in zip(
    [(0, 0, -22.8), (-34, 0, -15), (-55, -49, -8), (-55, -56, 78), (-55, -45, 100)],
    [(-34, 0, -15), (-55, -49, -8), (-55, -56, 78), (-55, -45, 100), (-55, -31, 93.7)],
):
    add("V3", "Vakum hattı • rota", beam(p, q, 2), cyan, "vac", "Şematik")
add("L2", "Z rayı", box((78, 0, 20), (5, 7, 94)), silver, "vac")
add("L2", "Z araba", box((73, 0, -19.3), (5, 17, 23)), blue, "pad")
add("E2", "Z ölçeği", box((82, 0, 20), (2, 8, 90)), brass, "vac")
add("E2", "Z okuma kafası", box((87, 0, -19), (8, 15, 12), 1), blue, "pad")
# Two independent drives. Both transmit via the hinge line, one through
# the stub and the other through a second belt to the tray.
ak = cq.importers.importStep(sys.argv[3]).val()
ak = ak.translate(ak.BoundingBox().center * -1)
add("F1", "Z kılavuz mesnedi", box((87, 0, 27), (6, 26, 12), 1), ink, "vac", rfq)
add("F4", "Alt kızak bağlantısı", box((71, 0, -33.3), (6, 12, 5)), silver, "pad", rfq)
add(
    "F2",
    "Enkoder konsolu",
    box((0, 61.25, 4.7), (16, 17.5, 4), 1),
    silver,
    "slide",
    rfq,
)
add("F2", "Konsol dikmesi", box((0, 68, -1.65), (16, 4, 8.7), 1), silver, "slide", rfq)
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
    add("S5", "Rulo mili", cyl((x, 0, z), 2, 178, "y"), silver, group)
    add("R3", "ECX FLAT 22 S", cyl((x, s * 100, z), 11, 22, "y"), ink, group)
    add("S3", "Mesnet boynu", box((x, s * 79, z + 14), (12, 4, 6), 1), ink, group, rfq)
    add(
        "S3",
        "Motor braketi",
        box((x, s * 85, z + 5), (18, 8, 24), 2).cut(cyl((x, s * 85, z), 2, 10, "y")),
        silver,
        group,
        rfq,
    )
add(
    "S3", "Sol yan taşıyıcı", box((-187, -75, -40), (60, 4, 6), 1), silver, "scoop", rfq
)
add("S3", "Sağ yan taşıyıcı", box((-177, 75, -40), (22, 4, 6), 1), silver, "scoop", rfq)
asm.export(str(out / "ASTRA.step"))
(out / "parts.json").write_text(json.dumps(meshes, separators=(",", ":")))
print(len(meshes), "components")
# Report solid overlaps; exclude shell geometry, schematic lines and reference card.
hits = []
bounds = [s.BoundingBox() for n, s in parts]
for i, (a, u) in enumerate(parts):
    if not u.Solids() or meshes[i]["kind"] in ("Referans", "Şematik"):
        continue
    for j, (b, v) in enumerate(parts[:i]):
        if meshes[j]["kind"] in ("Referans", "Şematik") or not v.Solids():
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
