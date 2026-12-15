"""MuJoCo scene: table, fixed spring magazine, discard bin, playing cards and the end effector.

Frame: x right (dealer view), y towards the players, z up, metres, kg, N.
The end effector (EOAT) is a free body welded to a mocap target: the arm follows the
scripted tool path and the weld keeps real velocities, so contacts are damped correctly.

EOAT, everything in contact with the cards:
  * one vacuum pad on a 45 mm linear Z axis (suction = switched weld pad->card)
  * flipper: a feed slide (linear axis 2) carries a servo whose two fingers clamp the
    card's short edge; the upper finger is spring-loaded (2 N). A cam on the slide holds
    the jaw open while the fingers travel and releases it at the end of the stroke, so the
    fingers never drag the card. Servo 180 deg about the card's long axis turns it over.
  * scoop on a servo hinge: thin lip in the felt nap, ramp that flattens into a seat,
    side walls that narrow from 150 mm to the 94 mm seat, a sprung foam intake roller
    at the mouth, a sprung hold-down roller at the top of the ramp and a bottom feed roller: a new card is driven in under
    the stack that already rests on the seat (bottom feed), the back wall squares it and a
    sprung pressure plate on the stack keeps it from being thrown up and reshuffled.
"""
from __future__ import annotations

import math

from .round_plan import N_CARDS

# ----------------------------------------------------------------------------- design values

CARD = {"w": 0.063, "l": 0.088, "t": 0.0003, "mass": 0.0018}


PLATE = {"x": 0.140, "y": 0.080, "t": 0.004}           # CFRP carrier
PAD = {"r": 0.0125, "t": 0.004, "hang": 0.021, "stroke": 0.050}
E_GRIP = 0.036     # pad extension at which the card plane meets the fingers
E_CARRY = 0.045    # pad extension while carrying/placing: card 9 mm below the fingers

FLIP = {"park_tip": 0.046, "grip_tip": 0.034, "finger_len": 0.020, "finger_w": 0.024,
        "finger_t": 0.0015, "preload": 2.0, "gap": 0.0006}
FLIP_FEED = FLIP["park_tip"] - FLIP["grip_tip"]       # 12 mm feed stroke
Z_GRIP = -(PAD["hang"] + PAD["t"] + E_GRIP) - CARD["t"] / 2   # card mid-plane at the fingers (tool frame)

HINGE = (-0.100, 0.0, -0.045)                          # scoop hinge in the tool frame (40 mm drop bracket)
# floor profile from the lip tip backwards: (length, angle deg). Steep at the mouth, flat seat at the back.
# seat = 75 % of the 63 mm card; the other 25 % overhangs the curve and the ramp with ~3 mm under it
PROFILE = [(0.014, 17.7), (0.050, 17.7), (0.006, 12.0), (0.006, 6.0), (0.047, 0.0)]
SCOOP = {"reach": 0.1228, "drop": 0.030, "mouth": 0.150, "seat_w": 0.094, "wall_h": 0.030,
         "lip_t": 0.0002, "floor_t": 0.004, "funnel": (0.030, 0.070), "cover_h": 0.015}
ROLLER = {"r": 0.011, "len": 0.140, "s": 0.016}       # mouth roller; s = distance along the floor from the lip
FEEDER = {"r": 0.006, "len": 0.080, "s": 0.071, "protrude": 0.0008}   # bottom feed roller under the overhang, 5 mm before the seat
GUIDE = {"r": 0.006, "len": 0.100, "s": 0.050}                        # sprung hold-down roller at the top of the ramp
GATE = (-.082, 0., -.019)  # pivot under the ramp, clear of the 63 mm card
LIP_IN_TOOL = (HINGE[0] - SCOOP["reach"], HINGE[2] - SCOOP["drop"])

SHOE = {"pos": (-0.345, 0.025), "inner": (0.0634, 0.0886), "wall": 0.004,
        "capacity": 416, "stack_top": 0.165, "standby": 0.275}
BIN = {"pos": (0.45, 0.035), "inner": (0.12, 0.15), "wall": 0.005, "top": 0.080, "floor": 0.012}

NAP = 0.0006       # lip runs 0.6 mm into the felt nap; the scoop does not collide with the felt

SPOT_R = 0.62
SPOT_DEG = [-69, -46, -23, 0, 23, 46, 69]
HOLE_CARD = (0.11, 0.42)
UP_CARD = (-0.03, 0.42)

FRICTION = {"felt": 0.55, "card": 0.30, "pad": 1.2, "lip": 0.10, "floor": 0.15, "roller": 1.5, "finger": 0.8}


def spot_card(spot: int, index: int = 0) -> tuple[float, float, float]:
    """Plan position and yaw of card `index` in a fanned hand at spot S(spot+1)."""
    th = math.radians(SPOT_DEG[spot])
    r = SPOT_R + 0.025 * index
    t = 0.012 * index
    x = math.sin(th) * r + math.cos(th) * t
    y = math.cos(th) * r - math.sin(th) * t
    return x, y, -th


def profile_points():
    """Floor top line in the hinge frame (x towards the back, z up) from the lip tip, with arc length s."""
    x, z, s = -SCOOP["reach"], -SCOOP["drop"], 0.0
    pts = [(x, z, s)]
    for length, deg in PROFILE:
        a = math.radians(deg)
        x += length * math.cos(a)
        z += length * math.sin(a)
        s += length
        pts.append((x, z, s))
    return pts


def floor_at(s: float):
    """(x, z, angle) of the floor top line at arc length s from the lip (hinge frame)."""
    pts = profile_points()
    for (x0, z0, s0), (x1, z1, s1), (_, deg) in zip(pts, pts[1:], PROFILE):
        if s <= s1 or s1 == pts[-1][2]:
            u = (s - s0) / (s1 - s0)
            return x0 + (x1 - x0) * u, z0 + (z1 - z0) * u, math.radians(deg)
    raise ValueError(s)


def half_width(s: float) -> float:
    a, b = SCOOP["funnel"]
    if s <= a:
        return SCOOP["mouth"] / 2
    if s >= b:
        return SCOOP["seat_w"] / 2
    u = (s - a) / (b - a)
    return SCOOP["mouth"] / 2 + (SCOOP["seat_w"] / 2 - SCOOP["mouth"] / 2) * u


KNEE_S = sum(length for length, _ in PROFILE[:-1])
SEAT_Z = profile_points()[-1][1]                       # seat top in the hinge frame
BACK_X = profile_points()[-1][0]


def lip_offset(phi):
    """Lip tip (x, z) in the tool frame with the scoop hinge at `phi` rad (positive lifts the lip)."""
    ox = HINGE[0] - SCOOP["reach"] * math.cos(phi) - SCOOP["drop"] * math.sin(phi)
    oz = HINGE[2] + SCOOP["reach"] * math.sin(phi) - SCOOP["drop"] * math.cos(phi)
    return ox, oz


# ----------------------------------------------------------------------------- MJCF


def _f(v):
    return " ".join(f"{x:.6f}" for x in v)


def _box(name, pos, half, rgba, cls="", extra=""):
    c = f' class="{cls}"' if cls else ""
    return f'<geom name="{name}" type="box" pos="{_f(pos)}" size="{_f(half)}" rgba="{rgba}"{c} {extra}/>'


def _qy(a):
    """Rotation of `a` rad about +y (MuJoCo w x y z)."""
    return (math.cos(a / 2), 0.0, math.sin(a / 2), 0.0)


def _qz(a):
    return (math.cos(a / 2), 0.0, 0.0, math.sin(a / 2))


def shoe_cards() -> list[tuple[str, float, float, float]]:
    """The round's cards in the magazine (all backs up): (name, x, y, z); c01 on top (dealt first)."""
    sx, sy = SHOE["pos"]
    t = CARD["t"]
    base = SHOE["stack_top"] - N_CARDS * t             # top of reserve pack under the dynamic cards
    return [(f"c{k + 1:02d}", sx, sy, base + (N_CARDS - 1 - k) * t + t / 2 + 0.000001 * (N_CARDS - k))
            for k in range(N_CARDS)]


def build_mjcf() -> str:
    c = CARD
    hc = (c["w"] / 2, c["l"] / 2, c["t"] / 2)
    sx, sy = SHOE["pos"]
    iw, il = SHOE["inner"]
    w = SHOE["wall"]
    bx, by = BIN["pos"]
    bw, bl = BIN["inner"]
    bwall = BIN["wall"]
    dyn_base = SHOE["stack_top"] - N_CARDS * c["t"]

    # The unplayed cards ride with the spring plate as one rigid pack.
    remaining = SHOE["capacity"] - N_CARDS
    height = remaining * c["t"]
    mass = remaining * c["mass"]
    top = SHOE["stack_top"]
    gate = top - .00042
    col = "0.12 0.12 0.13 1"
    magazine = [
        f'<body name="magazine" pos="{sx} {sy} 0">',
        _box("mag_wall_l", (-(iw+w)/2, 0, top/2), (w/2, il/2+w, top/2), col, "hard"),
        _box("mag_wall_r", ((iw+w)/2, 0, gate/2), (w/2, il/2+w, gate/2), col, "hard"),
    ]
    for sign, side in [(-1, "b"), (1, "f")]:
        magazine.append(_box(f"mag_wall_{side}", (0, sign*(il+w)/2, top/2),
                             (iw/2, w/2, top/2), col, "hard"))
        magazine.append(_box(f"mag_stop_{side}", (0, sign*(il/2+.001), top+.001),
                             (iw/2, .004, .001), col, "hard"))
    # Preload balances the pack weight plus the force at the retaining lips.
    preload = .012 + mass * 9.81 / 60
    magazine.extend([
        f'<body name="follower" pos="0 0 {dyn_base-height-.002}">',
        f'<joint name="spring" type="slide" axis="0 0 1" stiffness="60" springref="{preload}" '
        f'damping="8" range="-.003 {N_CARDS*c["t"]}"/>',
        _box("platform", (0,0,0), (.031,.043,.002), col, "hard", 'mass=".018"'),
        _box("reserve_stack", (0,0,.002+height/2), (hc[0],hc[1],height/2), col, "hard", f'mass="{mass}"'),
        '</body></body>',
    ])

    statics = [
        '<geom name="felt" type="plane" pos="0 0.45 0" size="1.0 0.6 0.01" rgba="0.06 0.36 0.24 1" class="felt"/>',
        f'<body name="liner" pos="{bx} {by} {BIN["floor"]-.0015}">'
        '<joint name="buffer" type="slide" axis="0 0 1" range="-.008 0" stiffness="800" springref=".001" damping="10" solreflimit=".0005 1"/>'
        + _box("bin_floor",(0,0,0),(bw/2,bl/2,.0015),"0.23 0.16 0.10 1","hard",'mass=".010"') + '</body>',
        _box("bin_wall_l", (bx - bw / 2 - bwall / 2, by, BIN["top"] / 2), (bwall / 2, bl / 2 + bwall, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_r", (bx + bw / 2 + bwall / 2, by, BIN["top"] / 2), (bwall / 2, bl / 2 + bwall, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_f", (bx, by + bl / 2 + bwall / 2, BIN["top"] / 2), (bw / 2, bwall / 2, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_b", (bx, by - bl / 2 - bwall / 2, BIN["top"] / 2), (bw / 2, bwall / 2, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
    ]

    cards = shoe_cards()
    card_xml = "".join(
        f'<body name="{n}" pos="{x:.6f} {y:.6f} {z:.6f}" quat="0 0 1 0"><freejoint/>'
        f'<geom name="{n}_g" type="box" size="{_f(hc)}" mass="{c["mass"]}" class="cardc" rgba="0.95 0.94 0.90 1"/></body>'
        for n, x, y, z in cards)

    # ---- single vacuum pad (gravity-compensated: its axis holds position)
    pad = (
        '<geom name="coil" type="cylinder" pos="0 0 0.013" size="0.016 0.011" rgba="0.55 0.56 0.6 1" class="tool"/>'
        f'<body name="pad" pos="0 0 {-PAD["hang"]}" gravcomp="1">'
        f'<joint name="zpad" type="slide" axis="0 0 -1" range="0 {PAD["stroke"]}" damping="4" armature="0.05"/>'
        '<geom name="rod" type="cylinder" pos="0 0 0.010" size="0.005 0.010" rgba="0.7 0.7 0.72 1" class="ghost" mass="0.02"/>'
        f'<geom name="pad_g" type="cylinder" pos="0 0 {-PAD["t"] / 2}" size="{PAD["r"]} {PAD["t"] / 2}" rgba="0.15 0.15 0.17 1" class="pad" mass="0.03"/>'
        '</body>')

    # ---- flipper: feed slide (-y, towards the card) -> servo rotor (axis y, card mid-plane) -> two fingers
    F = FLIP
    ft, fl, fw, gap = F["finger_t"], F["finger_len"], F["finger_w"], F["gap"]
    root_y = F["park_tip"] + fl
    cham_a, cham_len = math.radians(25), 0.003
    lower_c = (0, -fl / 2 + cham_len / 2, -c["t"] / 2 - gap - ft / 2)
    # lead-in chamfers: the lower finger tip bends down, the upper one up (+-1.2 mm capture range)
    low_cham_c = (0, -fl + cham_len / 2 - 0.0003,
                  -c["t"] / 2 - gap - ft / 2 * math.cos(cham_a) - cham_len / 2 * math.sin(cham_a))
    up_c = (0, -fl / 2 + 0.002, -c["t"] / 2 - gap + ft / 2)   # at rest it lies on the lower finger: any card lifts it
    cham_c = (0, -fl + cham_len / 2 - 0.0003,
              -c["t"] / 2 - gap + ft / 2 * math.cos(cham_a) + cham_len / 2 * math.sin(cham_a))
    stiff = 2000.0
    flipper = (
        f'<body name="feed" pos="0 {root_y:.6f} {Z_GRIP:.6f}" gravcomp="1">'
        f'<joint name="feed" type="slide" axis="0 -1 0" range="0 {FLIP_FEED + 0.001:.4f}" damping="3" armature="0.02" solreflimit="0.001 1"/>'
        '<geom name="feed_rail" type="box" pos="0 0.022 0.030" size="0.008 0.030 0.004" rgba="0.45 0.46 0.5 1" class="ghost" mass="0.04"/>'
        '<geom name="servo_f" type="box" pos="0 0.016 0" size="0.012 0.012 0.010" rgba="0.18 0.18 0.2 1" class="ghost" mass="0.04"/>'
        '<body name="rotor" pos="0 0 0" gravcomp="1">'
        '<joint name="flip" type="hinge" axis="0 1 0" damping="0.002" armature="0.0002"/>'
        '<geom name="horn" type="cylinder" pos="0 0.002 0" quat="0.7071 0.7071 0 0" size="0.009 0.002" rgba="0.85 0.85 0.88 1" class="ghost" mass="0.005"/>'
        + _box("finger_lo", lower_c, (fw / 2, fl / 2 - cham_len / 2, ft / 2), "0.85 0.35 0.15 1", "fingerc", 'mass="0.004"')
        + _box("finger_lo_cham", low_cham_c, (fw / 2, cham_len / 2, ft / 2), "0.85 0.35 0.15 1", "fingerc",
               f'quat="{_f((math.cos(cham_a / 2), math.sin(cham_a / 2), 0, 0))}" mass="0.001"')
        + '<body name="finger_up" pos="0 0 0" gravcomp="1">'
          f'<joint name="clamp" type="slide" axis="0 0 1" range="0 0.003" stiffness="{stiff}" springref="{-F["preload"] / stiff:.6f}" damping="0.3" armature="0.001" solreflimit="0.0005 1" solimplimit="0.99 0.999 0.0001"/>'
        + _box("finger_up_g", up_c, (fw / 2, fl / 2 - 0.002, ft / 2), "0.95 0.55 0.2 1", "fingerc", 'mass="0.003"')
        + _box("finger_cham", cham_c, (fw / 2, cham_len / 2, ft / 2), "0.95 0.55 0.2 1", "fingerc",
               f'quat="{_f((math.cos(-cham_a / 2), math.sin(-cham_a / 2), 0, 0))}" mass="0.001"')
        + '</body></body></body>')

    # ---- scoop
    pts = profile_points()
    meshes, floor_geoms = [], []
    ft_ = SCOOP["floor_t"]
    for k, ((x0, z0, s0), (x1, z1, s1), (length, deg)) in enumerate(zip(pts, pts[1:], PROFILE)):
        if k == 0:
            continue                                   # the first 14 mm is the lip
        a = math.radians(deg)
        if k == 1:
            # Split the inclined floor at the pivot. Only the downstream part opens.
            split = (GATE[0]-x0)/math.cos(a)
            xm, zm = GATE[0], z0+split*math.sin(a)
            # Match both ramp halves to the narrowing guide, including the hinge seam.
            knee = SCOOP["funnel"][0] - s0
            edges = [(0., half_width(s0)), (knee, half_width(s0)), (split, half_width(s0+split))]
            fixed = " ".join(f"{u-split/2:.7f} {side*(width-.001):.7f} {z:.6f}"
                             for u, width in edges for side in (-1, 1) for z in (-ft_/2, ft_/2))
            meshes.append(f'<mesh name="fixed_m" vertex="{fixed}"/>')
            center = ((x0+xm)/2+math.sin(a)*ft_/2, 0, (z0+zm)/2-math.cos(a)*ft_/2)
            floor_geoms.append(f'<geom name="fixed_ramp" type="mesh" mesh="fixed_m" pos="{_f(center)}" '
                               f'quat="{_f(_qy(-a))}" class="scoopc" mass=".009"/>')
            x0, z0, length, s0 = xm, zm, length-split, s0+split
        hx = length / 2 + (0.0012 if 1 < k < len(PROFILE) - 1 else 0.0)
        verts = " ".join(f"{x:.6f} {side*(half_width(s)-.001):.6f} {z:.6f}"
                         for x, s in ((-hx,s0),(hx,s1)) for side in (-1,1) for z in (-ft_/2,ft_/2))
        meshes.append(f'<mesh name="floor{k}_m" vertex="{verts}"/>')
        nx, nz = -math.sin(a), math.cos(a)
        cx, cz = (x0 + x1) / 2 - nx * ft_ / 2, (z0 + z1) / 2 - nz * ft_ / 2
        floor_geoms.append(f'<geom name="floor{k}" type="mesh" mesh="floor{k}_m" pos="{cx:.6f} 0 {cz:.6f}" quat="{_f(_qy(-a))}" rgba="0.82 0.55 0.18 1" class="scoopc" mass="0.015"/>')
    (lx0, lz0, _), (lx1, lz1, _) = pts[0], pts[1]
    a0 = math.radians(PROFILE[0][1])
    lip = _box("lip", ((lx0 + lx1) / 2 + math.sin(a0) * SCOOP["lip_t"] / 2, 0, (lz0 + lz1) / 2 - math.cos(a0) * SCOOP["lip_t"] / 2),
               (PROFILE[0][0] / 2, SCOOP["mouth"] / 2, SCOOP["lip_t"] / 2), "0.96 0.96 0.96 1", "lipc", f'quat="{_f(_qy(-a0))}" mass="0.005"')

    # side walls: straight at the mouth, a funnel, straight along the seat
    walls = []
    a_s, b_s = SCOOP["funnel"]
    xa, za, _ = floor_at(a_s)
    xb, zb, _ = floor_at(b_s)
    z_hi = SEAT_Z + SCOOP["wall_h"]
    z_lo0 = za - 0.002                                 # 7 mm above the felt at the lip: cards outside the mouth pass under
    col = "0.82 0.55 0.18 0.55"
    for side in (-1, 1):
        sg = "l" if side < 0 else "r"
        hm, hs = SCOOP["mouth"] / 2 + 0.001, SCOOP["seat_w"] / 2 + 0.001
        # Radiused entry and throat tangent to the inner contact faces.
        # Trim the flat guides so no square end protrudes past either radius.
        radius = .005
        x_in = lx0 + radius
        slope = (hm - hs) / (xb - xa)
        theta = math.atan(slope)
        setback = (radius-.001) * math.tan(theta / 2)
        x_out = xb + setback
        for tag, x, y, low in (("nose", x_in, hm, z_lo0), ("throat", x_out, hs, zb-.008)):
            walls.append(f'<geom name="wall_{sg}_{tag}" type="cylinder" class="scoopc" '
                         f'pos="{x} {side*(y+radius-.001)} {(low+z_hi)/2}" '
                         f'size="{radius} {(z_hi-low)/2}" mass=".001" rgba="{col}"/>')
        walls.append(_box(f"wall_{sg}0", ((x_in + xa) / 2, side * hm, (z_lo0 + z_hi) / 2),
                          ((xa - x_in) / 2, .001, (z_hi - z_lo0) / 2), col, "scoopc", 'mass="0.004"'))
        end = x_out - (radius-.001)*math.sin(theta)
        mid = (xa+end)/2
        ln = (end-xa)/math.cos(theta)
        # Follow the ramp underside instead of leaving a square projecting corner.
        guide = " ".join(f"{x:.6f} {y:.6f} {z:.6f}"
                         for x, low in ((-ln/2, z_lo0), (ln/2, zb-.004))
                         for y in (-.001,.001) for z in (low,z_hi))
        meshes.append(f'<mesh name="funnel_{sg}" vertex="{guide}"/>')
        walls.append(f'<geom name="wall_{sg}1" type="mesh" mesh="funnel_{sg}" '
                     f'pos="{mid} {side*(hm-slope*(mid-xa))} 0" quat="{_f(_qz(-side*theta))}" '
                     f'rgba="{col}" class="scoopc" mass=".005"/>')
        walls.append(_box(f"wall_{sg}2", ((x_out+BACK_X)/2, side*hs, (zb-.008+z_hi)/2),
                          ((BACK_X-x_out)/2,.001,(z_hi-zb+.008)/2), col,"scoopc",'mass="0.004"'))
    # Spring pressure during pickup. A unilateral actuator lifts the plate for discharge.
    px0 = BACK_X - CARD["w"] + 0.004               # over the whole card, overhang included
    presser = (
        f'<body name="presser" pos="{(px0 + BACK_X) / 2:.6f} 0 {SEAT_Z + 0.0006 + 0.001:.6f}">'
        f'<joint name="press" type="slide" axis="0 0 1" range="0 {SCOOP["cover_h"]}" stiffness="30" springref="-0.008" damping="5" solreflimit="0.002 1"/>'
        + _box("presser_g", (0, 0, 0), ((BACK_X - px0) / 2 - 0.001, SCOOP["seat_w"] / 2 - 0.004, 0.001), "0.82 0.55 0.18 0.45", "scoopc", 'mass="0.01"')
        # lead-in: the front edge bends up 30 deg so a card never meets the plate's edge face
        + _box("presser_lead", (-(BACK_X - px0) / 2 - 0.0035, 0, 0.0018), (0.004, SCOOP["seat_w"] / 2 - 0.004, 0.001), "0.82 0.55 0.18 0.45", "scoopc",
               f'quat="{_f(_qy(math.radians(30)))}" mass="0.002"')
        + '</body>')
    back = _box("back", (BACK_X + 0.002, 0, (SEAT_Z - 0.008 + z_hi) / 2), (0.002, SCOOP["seat_w"] / 2 + 0.002, (z_hi - SEAT_Z + 0.008) / 2), "0.82 0.55 0.18 1", "scoopc", 'mass="0.01"')

    rx, rz, ra = floor_at(ROLLER["s"])
    rnx, rnz = -math.sin(ra), math.cos(ra)
    rcx, rcz = rx + rnx * (ROLLER["r"] - 0.0005), rz + rnz * (ROLLER["r"] - 0.0005)
    gx, gz, ga = floor_at(GUIDE["s"])
    gnx, gnz = -math.sin(ga), math.cos(ga)
    gcx, gcz = gx + gnx * (GUIDE["r"] - 0.0003), gz + gnz * (GUIDE["r"] - 0.0003)
    fx, fz, fa = floor_at(FEEDER["s"])
    fnx, fnz = -math.sin(fa), math.cos(fa)
    fcx, fcz = fx - fnx * (FEEDER["r"] - FEEDER["protrude"]), fz - fnz * (FEEDER["r"] - FEEDER["protrude"])
    hs = SCOOP["seat_w"] / 2 + 0.002
    scoop = (
        f'<body name="scoop" pos="{_f(HINGE)}">'
        '<joint name="hinge" type="hinge" axis="0 1 0" range="-1.1 1.1" damping="0.08" armature="0.002"/>'
        f'<geom name="servo" type="cylinder" pos="{BACK_X + 0.004:.6f} {SCOOP["mouth"] / 2 + 0.014:.6f} 0" quat="0.7071 0.7071 0 0" size="0.012 0.010" rgba="0.2 0.2 0.22 1" class="ghost" mass="0.06"/>'
        + floor_geoms[0] + lip + "".join(walls) + back + presser
        + f'<body name="roller" pos="{rcx:.6f} 0 {rcz:.6f}">'
          f'<joint name="lift" type="slide" axis="{rnx:.5f} 0 {rnz:.5f}" range="0 0.006" stiffness="60" springref="-0.004" damping="2.0" solreflimit="0.002 1"/>'
          '<joint name="spin" type="hinge" axis="0 1 0" damping="0.000002" armature="0.000002"/>'
          f'<geom name="roller_g" type="cylinder" quat="0.7071 0.7071 0 0" size="{ROLLER["r"]} {ROLLER["len"] / 2}" rgba="0.95 0.85 0.25 1" class="rollerc" mass="0.01"/>'
          '</body>'
        + f'<geom name="motor" type="cylinder" pos="{rcx:.6f} {SCOOP["mouth"] / 2 + 0.016:.6f} {rcz:.6f}" quat="0.7071 0.7071 0 0" size="0.009 0.014" rgba="0.25 0.25 0.28 1" class="ghost" mass="0.03"/>'
        # hold-down roller: keeps a card that leaves the ramp at speed on the floor, so it enters under the stack
        + f'<body name="guide" pos="{gcx:.6f} 0 {gcz:.6f}">'
          f'<joint name="glift" type="slide" axis="{gnx:.5f} 0 {gnz:.5f}" range="0 0.008" stiffness="40" springref="-0.004" damping="1.0" solreflimit="0.002 1"/>'
          '<joint name="gspin" type="hinge" axis="0 1 0" damping="0.000001" armature="0.000001"/>'
          f'<geom name="guide_g" type="cylinder" quat="0.7071 0.7071 0 0" size="{GUIDE["r"]} {GUIDE["len"] / 2}" rgba="0.95 0.85 0.25 1" class="rollerc" mass="0.006"/>'
          '</body>'
        + '<body name="trapdoor">'
        + f'<joint name="gate" type="hinge" axis="0 1 0" pos="{_f(GATE)}" range="0 1.57" armature=".0005"/>'
        + "".join(floor_geoms[1:])
        + f'<body name="feeder" pos="{fcx:.6f} 0 {fcz:.6f}">'
          '<joint name="feed_spin" type="hinge" axis="0 1 0" damping="0.000001" armature="0.000001"/>'
          f'<geom name="feeder_g" type="cylinder" quat="0.7071 0.7071 0 0" size="{FEEDER["r"]} {FEEDER["len"] / 2}" rgba="0.2 0.2 0.22 1" class="feederc" mass="0.006"/>'
          '</body>'
        + f'<geom name="feed_motor" type="cylinder" pos="{fcx:.6f} {-(hs + 0.012):.6f} {fcz:.6f}" quat="0.7071 0.7071 0 0" size="0.007 0.010" rgba="0.25 0.25 0.28 1" class="ghost" mass="0.02"/>'
        + '</body></body>')

    tool = (
        f'<body name="tool_target" mocap="true" pos="{sx} {sy} {SHOE["standby"]}"/>'
        f'<body name="tool" pos="{sx} {sy} {SHOE["standby"]}" gravcomp="1"><freejoint name="tool_free"/>'
        + _box("plate", (-0.030, 0, 0), (PLATE["x"] / 2, PLATE["y"] / 2, PLATE["t"] / 2), "0.13 0.13 0.15 1", "tool")
        + '<geom name="flange" type="cylinder" pos="0 0 0.012" size="0.028 0.008" rgba="0.6 0.6 0.62 1" class="ghost"/>'
        + '<geom name="quill" type="cylinder" pos="0 0 0.12" size="0.010 0.10" rgba="0.75 0.75 0.78 1" class="ghost"/>'
        + _box("flip_bracket", (0, root_y + 0.034, Z_GRIP / 2 + 0.014), (0.008, 0.004, -Z_GRIP / 2 - 0.012), "0.45 0.46 0.5 1", "ghost")
        + _box("bracket_l", (HINGE[0], -(SCOOP["mouth"] / 2 + 0.024), HINGE[2] / 2), (0.010, 0.003, -HINGE[2] / 2 + 0.004), "0.45 0.46 0.5 1", "ghost")
        + _box("bracket_r", (HINGE[0], (SCOOP["mouth"] / 2 + 0.024), HINGE[2] / 2), (0.010, 0.003, -HINGE[2] / 2 + 0.004), "0.45 0.46 0.5 1", "ghost")
        + pad + flipper + scoop + '</body>')

    weld_xml = "".join(f'<weld name="vac_{n}" body1="pad" body2="{n}" active="false" solref="0.002 1" solimp="0.95 0.99 0.001"/>'
                       for n, *_ in cards)
    return f"""<mujoco model="dealer_eoat">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.00025" integrator="implicitfast" cone="elliptic" impratio="10" noslip_iterations="3">
    <flag multiccd="enable"/>
  </option>
  <default>
    <geom solref="0.004 1" solimp="0.95 0.99 0.0005" condim="3"/>
    <default class="felt"><geom friction="{FRICTION['felt']} 0.005 0.0001" contype="4" conaffinity="1" solref="0.002 1" solimp="0.99 0.999 0.0002"/></default>
    <default class="hard"><geom friction="0.4 0.005 0.0001" contype="4" conaffinity="3" solref="0.002 1" solimp="0.99 0.999 0.0002"/></default>
    <!-- Resolve 0.30 mm layers under the presser with a 1 ms contact time constant (4 steps). -->
    <default class="cardc"><geom friction="{FRICTION['card']} 0.002 0.0001" condim="4" solref="0.001 1" solimp="0.95 0.999 0.0001" contype="1" conaffinity="7"/></default>
    <default class="tool"><geom friction="0.3 0.005 0.0001" contype="2" conaffinity="1"/></default>
    <default class="pad"><geom friction="{FRICTION['pad']} 0.01 0.0001" contype="2" conaffinity="1"/></default>
    <default class="fingerc"><geom friction="{FRICTION['finger']} 0.01 0.0001" contype="2" conaffinity="1" solref="0.002 1" solimp="0.99 0.999 0.0002"/></default>
    <default class="scoopc"><geom friction="{FRICTION['floor']} 0.005 0.0001" contype="2" conaffinity="1" solref="0.002 1" solimp="0.99 0.999 0.0002"/></default>
    <default class="lipc"><geom friction="{FRICTION['lip']} 0.005 0.0001" contype="2" conaffinity="1"/></default>
    <default class="rollerc"><geom friction="{FRICTION['roller']} 0.01 0.0001" contype="2" conaffinity="1" solref="0.006 1" solimp="0.9 0.97 0.001"/></default>
    <default class="feederc"><geom friction="{FRICTION['roller']} 0.01 0.0001" contype="2" conaffinity="1" solref="0.003 1" solimp="0.95 0.99 0.0005"/></default>
    <default class="ghost"><geom contype="0" conaffinity="0"/></default>
  </default>
  <asset>
    {''.join(meshes)}
  </asset>
  <worldbody>
    <light pos="0 0.4 2" dir="0 0 -1"/>
    {''.join(statics)}
    {''.join(magazine)}
    {card_xml}
    {tool}
  </worldbody>
  <actuator>
    <position name="pad" joint="zpad" kp="6000" kv="60" ctrlrange="0 {PAD["stroke"]}" forcerange="-12 12"/>
    <position name="feed" joint="feed" kp="3000" kv="30" ctrlrange="0 {FLIP_FEED + 0.001:.4f}"/>
    <position name="flip" joint="flip" kp="2.0" kv="0.04" ctrlrange="-0.1 3.25"/>
    <!-- cam on the feed slide: holds the spring jaw open while the fingers travel, releases it at the end of the stroke.
         It can only push open (forcerange 0..8 N); with ctrl 0 the spring alone clamps. -->
    <position name="cam" joint="clamp" kp="8000" kv="10" ctrlrange="0 0.0025" forcerange="0 8"/>
    <position name="scoop" joint="hinge" kp="20" kv="0.4" ctrlrange="-1.1 1.1"/>
    <velocity name="roller" joint="spin" kv="0.002" ctrlrange="-150 150" forcerange="-0.006 0.006"/>
    <velocity name="guide" joint="gspin" kv="0.0005" ctrlrange="-300 300" forcerange="-0.002 0.002"/>
    <velocity name="feeder" joint="feed_spin" kv="0.0005" ctrlrange="-250 250" forcerange="-0.0024 0.0024"/>
    <position name="gate" joint="gate" kp="800" kv="1.4" ctrlrange="0 1.57"/>
    <position name="press_lift" joint="press" kp="1000" ctrlrange="0 0.015" forcerange="0 2"/>
  </actuator>
  <equality>
    <weld name="arm" body1="tool_target" body2="tool" solref="0.002 1" solimp="0.99 0.999 0.0002"/>
    {weld_xml}
  </equality>
</mujoco>
"""
