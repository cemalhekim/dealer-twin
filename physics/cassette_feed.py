"""ASTRA 04-S side feed: twin-pawl shuttle, closed turning cassette, open pocket.

Successor of the tip-flipper paddle. The paddle swung a card through a 92 mm arc
above the lane, needed 95 mm walls and took 1.1 s. Here the card turns about its
feed axis inside a closed cassette, half below the table, so the hood is 38 mm
high and the turn overlaps the robot's flight.

Local frame in mm, feed +X, pocket centre x=0, lane plane z=0 (felt level).
Magazine centre x=-182, cassette centre x=-91. One 91.8 mm stroke moves the
cassette card to the pocket and the magazine card to the cassette.

Contacts of cards with floors, cassette, spring pad, pawls and stops are solved
in MuJoCo. Pawl and cassette motions are commanded. Magazine singulation, motor
response and card bending are not modelled.
"""

import json
from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

from .scene import CARD, FRICTION
from .slider import ramp

L, W, T = (1000 * CARD[k] for k in ("l", "w", "t"))
PITCH = 91.0
STROKE = 91.8
PAWL_HOME = -136.0  # front face of the leading pawl, retracted
SLOT = 0.45  # half opening of the cassette about its axis
AXIS_Z = 0.15  # cassette axis, card mid-plane on the lane
POCKET_Z = -0.6
HOOD_TOP = 38.0
# Controller ticks at 100 Hz.
PUSH = 13
RETRACT = 10
TURN = 16
SETTLE = 1
CLEAR = 3  # previous card has left the pocket before the next push

CORNERS = np.array(list(product([-L / 2, L / 2], [-W / 2, W / 2], [-T / 2, T / 2])))


def pawl(t):
    """Carriage (x, z) in mm at t ms after the stroke command."""
    push, ret = PUSH * 10, RETRACT * 10
    x = STROKE * (ramp(t / push) - ramp((t - push - 8) / (ret - 8)))
    z = -4 * (ramp((t - push) / 8) - ramp((t - push - ret) / 8))
    return x, z


def model(mu, dt, preload):
    def m(v):
        return " ".join(f"{x * 0.001:.8f}" for x in v)

    def box(name, p, size, extra=""):
        return f'<geom name="{name}" type="box" pos="{m(p)}" size="{m(np.array(size) / 2)}" {extra}/>'

    def card(name, x, z):
        return (
            f'<body name="{name}" pos="{m((x, 0, z))}"><freejoint/>'
            + box(
                name,
                (0, 0, 0),
                (L, W, T),
                f'mass="{CARD["mass"]}" contype="1" conaffinity="3" friction="{mu} .0001 .00001"',
            )
            + "</body>"
        )

    h = SLOT
    plates = "".join(
        box(f"plate{s}", (0, 0, s * (h + 1)), (89, 66, 2)) for s in (-1, 1)
    ) + "".join(box(f"cheek{s}", (0, s * 32.75, 0), (89, 1.5, 2 * h)) for s in (-1, 1))
    pawls = "".join(
        box(f"pawl{k}{s}", (-1 - k * PITCH, s * 18, 0.0), (2, 5, 5))
        for k in (0, 1)
        for s in (-1, 1)
    )
    k = 60.0  # N/m leaf
    return mj.MjModel.from_xml_string(f"""<mujoco>
    <option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="10" noslip_iterations="2"/>
    <default><geom friction="{mu} .0001 .00001" priority="1" contype="2" conaffinity="1" solref=".00045 1" solimp=".99 .999 .00005"/></default>
    <worldbody>
    {box("deck", (-181.5, 0, -2), (91, 66, 4))}
    {box("pocket", (0.5, 0, POCKET_Z - 2), (91, 66, 4))}
    {box("stop", (45.25, 0, 0.2), (1.5, 66, 2.8), 'solref=".00025 1"')}
    {box("guide_l", (-0, 32.75, 0.7), (90, 1.5, 3.6))}
    {box("guide_r", (-0, -32.75, 0.7), (90, 1.5, 3.6))}
    {box("deck_l", (-181.5, 32.75, 1), (91, 1.5, 4))}
    {box("deck_r", (-181.5, -32.75, 1), (91, 1.5, 4))}
    <body name="shuttle"><joint type="slide" axis="1 0 0" armature="10"/><joint type="slide" axis="0 0 1" armature="10"/>{pawls}</body>
    <body name="cassette" pos="{m((-PITCH, 0, AXIS_Z))}"><joint type="hinge" axis="1 0 0" armature="10"/>{plates}
      <body name="leaf" pos="0 0 {(h + 3) * 0.001}"><joint name="leaf" type="slide" axis="0 0 1" range="-.0012 .002" limited="true"
        stiffness="{k}" springref="{-preload / k}" damping=".25" armature=".0004" solreflimit=".0005 1"/>
        <geom name="leaf" type="capsule" fromto="0 -.010 0 0 .010 0" size=".003" mass=".0004" friction=".2 .0001 .00001"/></body>
    </body>
    {card("a", -PITCH, AXIS_Z - h + T / 2)}
    {card("b", -2 * PITCH, T / 2)}
    </worldbody></mujoco>""")


def run(mu=FRICTION["card"], dt=0.0001, preload=0.20, turn=TURN, flip=True, record=False):
    """Push A to the pocket and B to the cassette, turn B, take A away, push B out."""
    mdl = model(mu, dt, preload)
    d = mj.MjData(mdl)
    a, b = d.body("a"), d.body("b")
    qa = mdl.jnt_qposadr[mdl.body("a").jntadr[0]]
    da = mdl.jnt_dofadr[mdl.body("a").jntadr[0]]
    first = (PUSH + RETRACT) * 10.0
    turn_ms = turn * 10.0
    second = first + turn_ms + 20
    total = second + (PUSH + RETRACT) * 10 + 30
    frames, corners = [], []
    depth = 0.0
    a_ready = b_ready = None
    ang = 0.0
    for i in range(round(total * 0.001 / dt)):
        t = (i + 1) * dt * 1000
        x, z = pawl(t if t < second else t - second)
        ang = np.pi * ramp((t - first) / turn_ms) if flip else 0.0
        q = np.array([(PAWL_HOME + x) * 0.001, z * 0.001, ang])
        if i == 0:
            d.qpos[:3] = [PAWL_HOME * 0.001, 0, 0]
        d.qvel[:3] = (q - d.qpos[:3]) / dt
        if a_ready is not None and t > second - 15:
            # The cup has taken A. It leaves the experiment.
            d.qpos[qa : qa + 3] = [0, 0, 0.3]
            d.qvel[da : da + 6] = 0
        mj.mj_step(mdl, d)
        if d.ncon:
            depth = min(depth, float(d.contact.dist.min()))
        if first <= t <= second and i % 10 == 0:
            corners.append(CORNERS @ b.xmat.reshape(3, 3).T + b.xpos * 1000)
        if a_ready is None and t >= (PUSH + SETTLE) * 10:
            a_ready = np.r_[a.xpos * 1000, np.linalg.norm(a.cvel[3:]) * 1000, a.xmat[8]]
        if b_ready is None and t >= second + (PUSH + SETTLE) * 10:
            b_ready = np.r_[b.xpos * 1000, np.linalg.norm(b.cvel[3:]) * 1000, b.xmat[8]]
        if i == round(second * 0.001 / dt) - 1:
            held = np.r_[b.xpos * 1000, b.xmat[8]]
        if record and (i + 1) % round(0.010 / dt) == 0:
            frames.append(
                [
                    *(a.xpos * 1000), *a.xquat, *(b.xpos * 1000), *b.xquat,
                    x, z, ang,
                ]
            )
    pts = np.array(corners).reshape(-1, 3) if corners else np.zeros((1, 3))
    want = -1 if flip else 1

    def seated(p, n):
        return bool(
            np.linalg.norm(p[:2]) <= 1.0
            and abs(p[2] - (POCKET_Z + T / 2)) < 0.06
            and n * p[4] > 0.999
        )

    r = {
        "mu": mu, "dt": dt, "preload": preload, "turn_ms": turn_ms,
        "a": np.round(a_ready, 4).tolist(), "b": np.round(b_ready, 4).tolist(),
        "held": np.round(held, 4).tolist(),
        "a_ok": seated(a_ready, 1), "b_ok": seated(b_ready, want),
        "peak": float(pts[:, 2].max()), "low": float(pts[:, 2].min()),
        "overlap_mm": -depth * 1000,
    }
    r["ok"] = bool(
        r["a_ok"] and r["b_ok"] and r["overlap_mm"] < 0.15 and r["peak"] < HOOD_TOP - 2
        and a_ready[3] < 60 and b_ready[3] < 60
    )
    return r, np.array(frames)


BORDER = 1.5  # mm of white card edge that may be glimpsed at the cassette mouth
PRINT = CORNERS * [1 - 2 * BORDER / L, 1 - 2 * BORDER / W, 1]


def hidden(points, angles, origin):
    """No printed point of the card can see any of four player eyes.

    `points` (N, k, 3) mm in the station frame, +X towards the players, with the
    cassette angle of each sample. The hood and the pit walls are closed. A ray can
    only leave between the two cassette plates and then through the slit under the
    flexible lip of the front plate.
    """
    points = np.asarray(points, float)
    normal = np.array([[0, -np.sin(a), np.cos(a)] for a in angles])[:, None]
    mouth, front, lip = -46.5, -45.8, 0.2
    for fit in (0.93, 1.0, 1.48, 2.64):
        eye = np.array([0, 0.35, 0.23]) + fit * np.array([0, 1.78, 0.95]) - origin
        ray = 1000 * np.array([eye[1], -eye[0], eye[2]]) - points

        def at(x):
            return points + ray * ((x - points[..., 0]) / ray[..., 0])[..., None]

        gap = np.abs(np.sum((at(mouth) - [0, 0, AXIS_Z]) * normal, axis=-1))
        z = at(front)[..., 2]
        if np.any((gap <= SLOT) & (z >= POCKET_Z) & (z <= lip)):
            return False
        if np.any(points[..., 0] > mouth):
            return False
    return bool(points[..., 2].max() < HOOD_TOP)


def export():
    nominal, frames = run(record=True)
    tests = [
        run(mu=mu, dt=dt, preload=p)[0]
        for mu, p, dt in product((0.20, 0.25, 0.30, 0.35, 0.40), (0.15, 0.20, 0.30), (0.0001, 0.00005))
    ]
    out = Path("out/slider")
    out.mkdir(parents=True, exist_ok=True)
    (out / "cassette.json").write_text(
        json.dumps({"result": nominal, "tests": tests, "frames": np.round(frames, 5).tolist()})
    )
    print(nominal)
    print("Koşullar", sum(t["ok"] for t in tests), "/", len(tests))
    return tests


if __name__ == "__main__":
    for t in export():
        if not t["ok"]:
            print(t)
