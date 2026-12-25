"""ASTRA side-feed cell. Local frame in mm, feed +X, deck left, pocket floor z=0."""

import json
from pathlib import Path
from itertools import product
import mujoco as mj
import numpy as np
from .scene import CARD, PAD, SHOE, FRICTION
from .round_plan import HOLE, rank

L, W, T = (round(1000 * CARD[k], 5) for k in ("l", "w", "t"))


def vec(v):
    return " ".join(str(x * 0.001) for x in v)


def model(mu=0.30, dt=0.0001):
    def box(n, p, w, attr=""):
        if not attr:
            attr = 'priority="1" friction=".30 .0001 .00001"'
        if n in ("ledge", "floor"):
            attr += ' solref=".00021 1"'
        return f'<geom name="{n}" type="box" pos="{vec(p)}" size="{vec(np.array(w) / 2)}" {attr}/>'

    def mobile(n, geom):
        return (
            f'<body name="{n}" pos="0 0 0"><joint type="slide" axis="1 0 0" armature="10"/><joint type="slide" axis="0 0 1" armature="10"/>'
            + geom
            + "</body>"
        )

    pad = mobile("pad", f'<geom name="pad" type="cylinder" size="{PAD["r"]} .002"/>')

    def card(n, x, z):
        return (
            f'<body name="{n}" pos="{vec((x, 0, z))}"><freejoint/>'
            + box(
                n,
                (0, 0, 0),
                (L, W, T),
                f'mass="{CARD["mass"]}" contype="1" conaffinity="3" friction="{mu} .0001 .00001"',
            )
            + "</body>"
        )

    xml = f"""<mujoco>
    <option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="10" noslip_iterations="2"/>
    <default><geom friction=".13 .0001 .00001" contype="2" conaffinity="1" solref=".00045 1" solimp=".99 .999 .00005"/></default>
    <worldbody>
    {box("floor", (45, 0, -2), (90, 65, 4))}
    {box("ledge", (-93, 0, 0), (186, 65, 6))}
    {box("end", (91, 0, 0), (2, 65, 6))}
    {box("near", (-35, 33.5, 45.5), (312, 2, 99))}
    {box("far", (-35, -33.5, 36), (312, 2, 80))}
    {mobile("slide", box("slide", (0, 0, 0), (2, 53, 2)))}
    {pad}
    {card("c15", -44, 3.15)}
    {card("c16", -138, 3.15)}
    </worldbody>
    <equality><weld name="grip" body1="pad" body2="c15" relpose="-.022 0 -.00215 1 0 0 0" active="false" solref=".0005 1" solimp=".99 .999 .0001" torquescale=".05"/></equality>
    </mujoco>"""
    return mj.MjModel.from_xml_string(xml)


def ramp(t):
    x = max(0, min(t, 1))
    return x * x * (3 - 2 * x)


# The first card is staged on the outgoing lane. The next one sits on
# the flush top of the magazine. No spring or singulation dynamics here.
ORIGIN = [SHOE["pos"][0] - 0.125, SHOE["pos"][1] + 0.01, SHOE["stack_top"] - 0.003]
CORNERS = np.array(list(product([-L / 2, L / 2], [-W / 2, W / 2], [-T / 2, T / 2])))


def special(index, seats):
    if not 1 <= seats <= 7:
        raise ValueError("1..7 seats")
    return index == 2 * (seats + 1)


def run(
    push=220,
    advance=26,
    h=95,
    delay=0,
    mu=FRICTION["card"],
    dt=0.0001,
    dur=190,
    half=44,
    record=False,
):
    m = model(mu, dt)
    d = mj.MjData(m)
    a, b = d.body("c15"), d.body("c16")
    frames = []
    hold = grip = flipped = False
    depth = adjust = target = 0.0
    corner_history = []
    for i in range(round(2.1 / dt)):
        t = i * dt * 1000
        # The blade clears the card on each return stroke.
        x = (
            -88.3
            + 88.2 * ramp((t - 20) / 210)
            - 182.3 * ramp((t - 248) / 150)
            + (94.4 + half) * ramp((t - 425) / 610)
        )
        z = 4.02 + 6 * ramp((t - 230) / 18) - 6 * ramp((t - 398) / 18)
        if t >= 1375:
            x = (
                (-88 + half)
                - (half + 22) * ramp((t - 1395) / 85)
                + 109.9 * ramp((t - 1595) / push)
            )
            z = 4.02 + 6 * ramp((t - 1380) / 15) - 6 * ramp((t - 1480) / 20)
        u = t - 1105
        # Clear the 3 mm downstream lip before starting lateral motion.
        travel = ramp((u - delay) / dur)
        dz = h * travel - 3.2
        path = max(0, dz) ** 2 / 4 if dz < 2 else dz - 1
        px = 0.0665 + 0.001 * advance * path / (h - 4.2)
        pz = (
            0.012 + 0.12515 * (1 - ramp((t - 850) / 190))
            - 0.0097 * ramp((t - 1045) / 50)
            + h * 0.001 * ramp(u / dur)
            + (135 - h) * 0.001 * ramp((u - 220) / 200)
        )
        if i == round(1.1 / dt):
            first = a.xpos.copy() * 1000
            held = b.xpos.copy() * 1000
            edge = held[0] + L / 2
            hold = (
                abs(edge - 44) < 0.5
                and abs(first[0] - 45) < 1
                and abs(first[2] - 0.15) < 0.03
            )
            grip = bool(
                hold
                and edge < px * 1000 - PAD["r"] * 1000
                and abs(px * 1000 - first[0]) + PAD["r"] * 1000 < L / 2
            )
            if grip:
                m.eq_data[0, 3:6] = a.xpos - [px, 0, pz]
                d.eq_active[0] = 1
            else:
                break
        if i == round(1.595 / dt):
            flipped = bool(b.xmat[8] < -0.98 and a.xpos[2] > 0.110)
        if t >= 1595 and not flipped:
            x = -110
        # The card can bridge the step with its trailing edge above a thin
        # blade. Use position feedback on the existing return-lift axis.
        if t >= 1595 and flipped and i % round(0.005 / dt) == 0:
            target = max(0, min(5, 1000 * b.xpos[2] + 44 * abs(b.xmat[6]) - 3.55))
        if t >= 1595 and flipped:
            adjust += max(-150 * dt, min(150 * dt, target - adjust))
            z += adjust
        q = np.array([(x - 1) * 0.001, z * 0.001, px, pz])
        if i == 0:
            d.qpos[:4] = q
        d.qvel[:4] = (q - d.qpos[:4]) / dt
        mj.mj_step(m, d)
        if d.ncon:
            depth = min(depth, float(d.contact.dist.min()))
        if record or i % 10 == 0:
            corners = CORNERS @ b.xmat.reshape(3, 3).T + b.xpos * 1000
            corner_history.append(corners)
        if record and i % round(0.005 / dt) == 0:

            def pose(c):
                return [*(c.xpos * 1000), *c.xquat]

            frames.append(
                np.round(
                    [
                        *pose(a),
                        *pose(b),
                        *pose(d.body("slide"))[:3],
                        *pose(d.body("pad"))[:3],
                    ],
                    6,
                ).tolist()
            )
    # Occlusion test: intersect each corner-to-eye ray with the opaque +Y wall.
    corners = np.array(corner_history).reshape(-1, 3)
    blocked = True
    for fit in (0.93, 1.0, 1.48, 2.64):
        eye = (
            np.array([0, 0.35, 0.23]) + fit * np.array([0, 1.78, 0.95]) - ORIGIN
        ) * 1000
        k = (34.5 - corners[:, 1]) / (eye[1] - corners[:, 1])
        hit = corners + (eye - corners) * k[:, None]
        blocked &= bool(
            (
                (k >= 0)
                & (hit[:, 0] >= -191)
                & (hit[:, 0] <= 121)
                & (hit[:, 2] <= 95)
                & (hit[:, 2] >= -4)
            ).all()
        )
    p = b.xpos * 1000
    err = float(np.linalg.norm(p[:2] - [45, 0]))
    limits = CORNERS @ b.xmat.reshape(3, 3).T + p
    seated = bool(
        np.all(
            (limits[:, 0] >= -0.05)
            & (limits[:, 0] <= 90.05)
            & (abs(limits[:, 1]) <= 32.55)
        )
        and abs(p[2] - 0.15) < 0.03
        and b.xmat[8] < -0.999
        and err <= 1
    )
    result = dict(
        mu=mu,
        dt=dt,
        advance=advance,
        height=h,
        half=half,
        first=first.tolist(),
        edge=float(edge),
        grip=grip,
        flipped=grip and flipped,
        final=p.tolist(),
        error=err,
        normal=float(b.xmat[8]),
        blocked=blocked,
        peak=float(corners[:, 2].max()),
        overlap_mm=-depth * 1000,
    )
    result["ok"] = bool(grip and flipped and seated and depth > -0.00015)
    return result, frames


def export():
    out = Path("out/slider")
    out.mkdir(exist_ok=True, parents=True)
    nominal, frames = run(record=True)
    refs = [
        run(mu=mu, half=half, dt=dt)[0]
        for mu, half, dt in product(
            (0.25, 0.30, 0.35), (43.75, 44, 44.25), (0.0001, 0.00005)
        )
    ]
    from .run_scenario import deal_plan

    context = [
        [rank(i), x, y, yaw, layer]
        for i, (_, x, y, yaw, layer, _) in enumerate(deal_plan()[: HOLE - 1])
    ]
    extra = [
        run(mu=mu, half=half, dt=0.00008)[0]
        for mu, half in product((0.27, 0.29, 0.31, 0.33), (43.8, 43.9, 44.1, 44.2))
    ]
    data = dict(
        context=context,
        extra=extra,
        result=nominal,
        frames=frames,
        tests=refs,
        origin=ORIGIN,
        labels=[rank(HOLE - 1), rank(HOLE)],
    )
    (out / "slider.json").write_text(json.dumps(data, ensure_ascii=False))
    print(nominal)
    print("Extra", sum(r["ok"] for r in extra), len(extra))
    print(sum(r["ok"] for r in refs), len(refs))


if __name__ == "__main__":
    export()
