"""MuJoCo scene: table, shoe box, discard bin, playing cards and the end effector.

Frame: x right (dealer view), y towards the players, z up, metres, kg, N.
The end effector (EOAT) is a free body welded to a mocap target: the arm is
assumed to follow the scripted tool path (the weld keeps real velocities, so
contacts on the moving scoop are damped correctly) (a SCARA with 5 kg payload carries a ~1 kg tool).
Everything that touches a card is simulated with contacts and friction: pads on a
voice-coil slide, vacuum as a switched weld (pad B to the card it touches), the
scoop on a position-servo hinge, and a torque-limited foam intake roller on a
sprung lift. The scoop does not collide with the felt: the lip height is set by
the arm Z (0.6 mm into the felt nap).
"""
from __future__ import annotations

import math

# ----------------------------------------------------------------------------- design values

CARD = {"w": 0.063, "l": 0.088, "t": 0.0003, "mass": 0.0018}
FELT_TOP = 0.0

PLATE = {"x": 0.29, "y": 0.115, "t": 0.004}           # CFRP pad carrier
PAD = {"x": 0.050, "y": 0.070, "t": 0.004, "pitch": 0.10, "hang": 0.021, "stroke": 0.040}
HINGE = (-0.145, 0.0, -0.045)                          # scoop hinge in tool frame, on a 40 mm drop bracket
SCOOP = {"reach": 0.125, "drop": 0.040, "width": 0.150, "wall_h": 0.030,
         "lip_t": 0.0002, "floor_t": 0.004}
ROLLER = {"r": 0.011, "len": 0.140, "at": (-0.111, -0.0245)}  # in hinge frame (x, z)
FLOOR_ANGLE = math.atan2(SCOOP["drop"], SCOOP["reach"])      # ~17.7 deg
LIP_IN_TOOL = (HINGE[0] - SCOOP["reach"], HINGE[2] - SCOOP["drop"])  # (-0.23, -0.045)

SHOE = {"pos": (0.0, 0.25), "inner": (0.066, 0.092), "wall": 0.006, "top": 0.050, "stack_top": 0.051}
BIN = {"pos": (0.45, 0.10), "inner": (0.12, 0.15), "wall": 0.005, "top": 0.080}

# The lip is a thin spring-steel/PTFE edge run NAP metres down into the felt nap (cloth over foam);
# the arm Z holds that height. The scoop does not collide with the felt, only with cards.
NAP = 0.0006

SPOT_R = 0.62
SPOT_DEG = [-69, -46, -23, 0, 23, 46, 69]
HOLE_CARD = (0.11, 0.42)
UP_CARD = (-0.03, 0.42)

FRICTION = {"felt": 0.55, "card": 0.30, "pad": 1.2, "lip": 0.10, "floor": 0.15, "roller": 1.5}


def spot_card(spot: int, index: int = 0) -> tuple[float, float, float]:
    """Plan position and yaw of card `index` in a fanned hand at spot S(spot+1)."""
    th = math.radians(SPOT_DEG[spot])
    r = SPOT_R + 0.025 * index
    t = 0.012 * index
    x = math.sin(th) * r + math.cos(th) * t
    y = math.cos(th) * r - math.sin(th) * t
    return x, y, -th


# ----------------------------------------------------------------------------- MJCF


def _box(name, pos, half, rgba, cls="", extra=""):
    p = " ".join(f"{v:.6f}" for v in pos)
    h = " ".join(f"{v:.6f}" for v in half)
    c = f' class="{cls}"' if cls else ""
    return f'<geom name="{name}" type="box" pos="{p}" size="{h}" rgba="{rgba}"{c} {extra}/>'


def build_mjcf(table_cards: list[tuple[str, float, float, float, bool]]) -> str:
    """table_cards: (name, x, y, yaw, face_up) for cards lying on the felt at t=0."""
    c = CARD
    hc = (c["w"] / 2, c["l"] / 2, c["t"] / 2)
    sx, sy = SHOE["pos"]
    iw, il = SHOE["inner"]
    w = SHOE["wall"]
    bx, by = BIN["pos"]
    bw, bl = BIN["inner"]
    bwall = BIN["wall"]

    statics = [
        # felt: soft contact so a pressed lip can sink ~0.5 mm into the cloth
        '<geom name="felt" type="plane" pos="0 0.45 0" size="1.0 0.6 0.01" rgba="0.06 0.36 0.24 1" class="felt"/>',
        # shoe box walls and the card stack under the top card
        _box("shoe_wall_l", (sx - iw / 2 - w / 2, sy, SHOE["top"] / 2), (w / 2, il / 2 + w, SHOE["top"] / 2), "0.12 0.12 0.13 1", "hard"),
        _box("shoe_wall_r", (sx + iw / 2 + w / 2, sy, SHOE["top"] / 2), (w / 2, il / 2 + w, SHOE["top"] / 2), "0.12 0.12 0.13 1", "hard"),
        _box("shoe_wall_f", (sx, sy + il / 2 + w / 2, SHOE["top"] / 2), (iw / 2, w / 2, SHOE["top"] / 2), "0.12 0.12 0.13 1", "hard"),
        _box("shoe_wall_b", (sx, sy - il / 2 - w / 2, SHOE["top"] / 2), (iw / 2, w / 2, SHOE["top"] / 2), "0.12 0.12 0.13 1", "hard"),
        _box("shoe_stack", (sx, sy, (SHOE["stack_top"] - c["t"]) / 2), (c["w"] / 2, c["l"] / 2, (SHOE["stack_top"] - c["t"]) / 2), "0.93 0.91 0.85 1", "hard"),
        # discard bin
        _box("bin_floor", (bx, by, 0.006), (bw / 2, bl / 2, 0.006), "0.23 0.16 0.10 1", "hard"),
        _box("bin_wall_l", (bx - bw / 2 - bwall / 2, by, BIN["top"] / 2), (bwall / 2, bl / 2 + bwall, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_r", (bx + bw / 2 + bwall / 2, by, BIN["top"] / 2), (bwall / 2, bl / 2 + bwall, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_f", (bx, by + bl / 2 + bwall / 2, BIN["top"] / 2), (bw / 2, bwall / 2, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
        _box("bin_wall_b", (bx, by - bl / 2 - bwall / 2, BIN["top"] / 2), (bw / 2, bwall / 2, BIN["top"] / 2), "0.30 0.21 0.13 1", "hard"),
    ]

    cards = []
    cards.append(("card_deal", sx, sy, 0.0, SHOE["stack_top"] - c["t"] + c["t"] / 2 + 0.00002, True))
    for name, x, y, yaw, up, *layer in table_cards:   # optional layer index stacks fanned cards
        k = layer[0] if layer else 0
        cards.append((name, x, y, yaw, c["t"] / 2 + k * c["t"] + 0.00002, up))
    card_xml = []
    for name, x, y, yaw, z, up in cards:
        # face_up: the printed face is the +z side of the box; face down = rolled 180 deg about y
        if up:
            q = (math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
        else:
            q = _qmul((math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)), (0, 0, 1, 0))
        card_xml.append(
            f'<body name="{name}" pos="{x:.6f} {y:.6f} {z:.6f}" quat="{q[0]:.6f} {q[1]:.6f} {q[2]:.6f} {q[3]:.6f}">'
            f'<freejoint/>'
            f'<geom name="{name}_g" type="box" size="{hc[0]} {hc[1]} {hc[2]}" mass="{c["mass"]}" class="cardc" rgba="0.95 0.94 0.90 1"/>'
            f'</body>')

    # ---- end effector, tool frame = plate centre
    pads = []
    for tag, px in (("A", PAD["pitch"]), ("B", 0.0), ("C", -PAD["pitch"])):
        pads.append(
            f'<geom name="coil{tag}" type="cylinder" pos="{px} 0 0.013" size="0.013 0.011" rgba="0.55 0.56 0.6 1" class="tool"/>'
            f'<body name="pad{tag}" pos="{px} 0 {-PAD["hang"]}">'
            f'<joint name="z{tag}" type="slide" axis="0 0 -1" range="0 {PAD["stroke"]}" damping="2" armature="0.05"/>'
            f'<geom name="rod{tag}" type="cylinder" pos="0 0 0.010" size="0.004 0.010" rgba="0.7 0.7 0.72 1" class="ghost" mass="0.01"/>'
            # hood: opaque cover 2 mm above the pad face, larger than the card, hides the face from cameras
            f'<geom name="hood{tag}" type="box" pos="0 0 -0.0015" size="0.036 0.049 0.0005" rgba="0.1 0.1 0.11 1" class="ghost"/>'
            f'<geom name="pad{tag}_g" type="box" pos="0 0 {-PAD["t"] / 2 + 0.0}" size="{PAD["x"] / 2} {PAD["y"] / 2} {PAD["t"] / 2}" rgba="0.15 0.15 0.17 1" class="pad" mass="0.02"/>'
            f'</body>')

    ang = FLOOR_ANGLE
    up = (math.cos(ang), math.sin(ang))          # up-slope direction (towards the hinge), xz
    nrm = (-math.sin(ang), math.cos(ang))        # plate normal, pointing up
    lip0 = (-SCOOP["reach"], -SCOOP["drop"])     # lip point in the hinge frame (top surface line)
    fl = math.hypot(SCOOP["reach"], SCOOP["drop"])
    lip_len = 0.014
    qf = (math.cos(-ang / 2), 0, math.sin(-ang / 2), 0)  # box +x along the up-slope direction

    def on_line(d0, d1, t):
        """Centre of a plate whose top face lies on the floor line from d0 to d1 (metres from the lip)."""
        m = (d0 + d1) / 2
        return (lip0[0] + up[0] * m - nrm[0] * t / 2, 0.0, lip0[1] + up[1] * m - nrm[1] * t / 2), (d1 - d0) / 2

    floor_c, floor_h = on_line(lip_len, fl, SCOOP["floor_t"])
    lip_c, lip_h = on_line(0.0, lip_len, SCOOP["lip_t"])
    wall_y = SCOOP["width"] / 2 + 0.001
    rx, rz = ROLLER["at"]
    scoop = (
        f'<body name="scoop" pos="{HINGE[0]} {HINGE[1]} {HINGE[2]}">'
        f'<joint name="hinge" type="hinge" axis="0 1 0" range="-1.05 1.05" damping="0.08" armature="0.002"/>'
        f'<geom name="servo" type="cylinder" pos="0 {wall_y + 0.012} 0" quat="0.7071 0.7071 0 0" size="0.012 0.010" rgba="0.2 0.2 0.22 1" class="ghost" mass="0.06"/>'
        # floor as a convex mesh: MuJoCo's box-box routine lets 0.3 mm cards sink into a moving plate
        + f'<geom name="floor" type="mesh" mesh="floor_m" pos="{floor_c[0]:.6f} 0 {floor_c[2]:.6f}" quat="{qf[0]:.6f} {qf[1]:.6f} {qf[2]:.6f} {qf[3]:.6f}" rgba="0.82 0.55 0.18 1" class="scoopc" mass="0.05"/>'
        + _box("lip", lip_c, (lip_h, SCOOP["width"] / 2, SCOOP["lip_t"] / 2), "0.96 0.96 0.96 1", "lipc", f'quat="{qf[0]:.6f} {qf[1]:.6f} {qf[2]:.6f} {qf[3]:.6f}" mass="0.005"')
        + _box("wall_l", (-SCOOP["reach"] / 2 + 0.004, -wall_y, -SCOOP["drop"] / 2 + 0.012), (SCOOP["reach"] / 2 - 0.004, 0.001, SCOOP["wall_h"] / 2 + 0.010), "0.82 0.55 0.18 0.55", "scoopc", 'mass="0.01"')
        + _box("wall_r", (-SCOOP["reach"] / 2 + 0.004, wall_y, -SCOOP["drop"] / 2 + 0.012), (SCOOP["reach"] / 2 - 0.004, 0.001, SCOOP["wall_h"] / 2 + 0.010), "0.82 0.55 0.18 0.55", "scoopc", 'mass="0.01"')
        + _box("back", (-0.003, 0, 0.0095), (0.002, SCOOP["width"] / 2, 0.0155), "0.82 0.55 0.18 1", "scoopc", 'mass="0.01"')
        # roller on a sprung rocker: rests on the floor with a light preload, lifts up to 6 mm to let a card stack pass
        + f'<body name="roller" pos="{rx} 0 {rz}">'
          f'<joint name="lift" type="slide" axis="{-math.sin(ang):.5f} 0 {math.cos(ang):.5f}" range="0 0.006" stiffness="60" springref="-0.004" damping="0.4"/>'
          f'<joint name="spin" type="hinge" axis="0 1 0" damping="0.0005" armature="0.0001"/>'
          f'<geom name="roller_g" type="cylinder" quat="0.7071 0.7071 0 0" size="{ROLLER["r"]} {ROLLER["len"] / 2}" rgba="0.95 0.85 0.25 1" class="rollerc" mass="0.01"/>'
          f'</body>'
        + f'<geom name="motor" type="cylinder" pos="{rx} {wall_y + 0.016} {rz}" quat="0.7071 0.7071 0 0" size="0.009 0.014" rgba="0.25 0.25 0.28 1" class="ghost" mass="0.03"/>'
        '</body>')

    tool = (
        '<body name="tool_target" mocap="true" pos="-0.25 0.30 0.12"/>'
        '<body name="tool" pos="-0.25 0.30 0.12" gravcomp="1"><freejoint name="tool_free"/>'
        + _box("plate", (0, 0, 0), (PLATE["x"] / 2, PLATE["y"] / 2, PLATE["t"] / 2), "0.13 0.13 0.15 1", "tool")
        + '<geom name="flange" type="cylinder" pos="0 0 0.012" size="0.028 0.008" rgba="0.6 0.6 0.62 1" class="ghost"/>'
        + '<geom name="quill" type="cylinder" pos="0 0 0.12" size="0.010 0.10" rgba="0.75 0.75 0.78 1" class="ghost"/>'
        + _box("manifold", (0.05, -0.040, 0.010), (0.020, 0.010, 0.006), "0.35 0.35 0.4 1", "ghost")
        + _box("bracket_l", (HINGE[0], -(SCOOP["width"] / 2 + 0.024), HINGE[2] / 2), (0.010, 0.003, -HINGE[2] / 2 + 0.004), "0.45 0.46 0.5 1", "ghost")
        + _box("bracket_r", (HINGE[0], (SCOOP["width"] / 2 + 0.024), HINGE[2] / 2), (0.010, 0.003, -HINGE[2] / 2 + 0.004), "0.45 0.46 0.5 1", "ghost")
        + "".join(pads) + scoop + '</body>')

    # suction: a weld from pad B to a card, switched on only while the vacuum is on and the pad touches the card
    hx_, hy_, hz_ = floor_h, SCOOP["width"] / 2, SCOOP["floor_t"] / 2
    floor_vertices = " ".join(f"{sx_ * hx_:.6f} {sy_ * hy_:.6f} {sz_ * hz_:.6f}" for sx_ in (-1, 1) for sy_ in (-1, 1) for sz_ in (-1, 1))
    weld_xml = "".join(f'<weld name="vac_{n}" body1="padB" body2="{n}" active="false" solref="0.002 1" solimp="0.95 0.99 0.001"/>'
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
    <default class="cardc"><geom friction="{FRICTION['card']} 0.002 0.0001" condim="4" contype="1" conaffinity="7"/></default>
    <default class="tool"><geom friction="0.3 0.005 0.0001" contype="2" conaffinity="1"/></default>
    <default class="pad"><geom friction="{FRICTION['pad']} 0.01 0.0001" contype="2" conaffinity="1"/></default>
    <default class="scoopc"><geom friction="{FRICTION['floor']} 0.005 0.0001" contype="2" conaffinity="1" solref="0.002 1" solimp="0.99 0.999 0.0002"/></default>
    <default class="lipc"><geom friction="{FRICTION['lip']} 0.005 0.0001" contype="2" conaffinity="1"/></default>
    <default class="rollerc"><geom friction="{FRICTION['roller']} 0.01 0.0001" contype="2" conaffinity="1" solref="0.006 1" solimp="0.9 0.97 0.001"/></default>
    <default class="ghost"><geom contype="0" conaffinity="0"/></default>
  </default>
  <asset>
    <mesh name="floor_m" vertex="{floor_vertices}"/>
  </asset>
  <worldbody>
    <light pos="0 0.4 2" dir="0 0 -1"/>
    {''.join(statics)}
    {''.join(card_xml)}
    {tool}
  </worldbody>
  <actuator>
    <position name="padA" joint="zA" kp="400" kv="12" ctrlrange="0 {PAD['stroke']}"/>
    <position name="padB" joint="zB" kp="400" kv="12" ctrlrange="0 {PAD['stroke']}"/>
    <position name="padC" joint="zC" kp="400" kv="12" ctrlrange="0 {PAD['stroke']}"/>
    <position name="scoop" joint="hinge" kp="20" kv="0.4" ctrlrange="-1.05 1.05"/>
    <velocity name="roller" joint="spin" kv="0.002" ctrlrange="-120 120" forcerange="-0.006 0.006"/>
  </actuator>
  <equality>
    <weld name="arm" body1="tool_target" body2="tool" solref="0.002 1" solimp="0.99 0.999 0.0002"/>
    {weld_xml}
  </equality>
</mujoco>
"""


def _qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)
