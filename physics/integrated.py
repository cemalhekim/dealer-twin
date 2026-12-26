"""Compose feeder contact runs, robot transfers and the recorded sweep at 100 Hz.

Two cells share the robot, the end effector and the round:
  slide  ASTRA 04-S  shuttle, turning cassette and an open pocket on the felt
  lift   ASTRA 04-L  under-table roller cage and vacuum elevator
"""

import itertools
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import mujoco as mj
import numpy as np

from . import cassette_feed as cf
from . import central_feed as lf
from .joint_path import NOMINAL, ROBOT, audit, forward, joints, profile, s_curve, smooth, transfer
from .reveal import reveal
from .round_plan import HOLE, INITIAL, round_plan
from .run_scenario import deal_plan
from .slider import ramp, special

LAYOUTS = {"slide": "integrated.json", "lift": "integrated-lift.json"}
O = np.array([0.0, 0.280, 0.0])  # pickup centre
WRIST = 0.092
CLOCK = -math.pi / 2  # scoop points at the players, away from the hood
CUP = 0.002
STROKE = 0.030
STROKE_TICKS = 6
LIFT_LEAD = 2  # vertical lift ticks before the arm starts to travel
THICK = 0.0003
SWEEP_JOIN = 24  # recorded ticks between the old clear command and the ready pose
TOOLING = ("scoop", "roller", "guide", "feeder", "presser", "trapdoor")


def yaw(a):
    return np.array([math.cos(a / 2), 0, 0, math.sin(a / 2)])


def mul(q, r):
    a = np.empty(4)
    mj.mju_mulQuat(a, np.asarray(q, float), np.asarray(r, float))
    return a


def rotate(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])


def heading(q):
    return 2 * math.atan2(q[3], q[0])


def blend(a, b, t):
    return a + (b - a) * ramp(t)


def pose(x, q=None):
    return np.r_[x, yaw(0) if q is None else q]


class Station:
    """Feeder frame: +X is the feed direction, card long side along X."""

    yaw = 0.0

    def world(self, x, q=None):
        return pose(
            O + rotate(np.asarray(x, float), self.yaw),
            mul(yaw(self.yaw), yaw(0) if q is None else q),
        )

    def place(self, x, q=None):
        """Table cards have their long side along local Y."""
        return self.world(x, mul(yaw(0) if q is None else q, yaw(-math.pi / 2)))


@lru_cache(maxsize=1)
def feeder_run():
    result, rows = cf.run(record=True)
    assert result["ok"], result
    return result, rows


@lru_cache(maxsize=1)
def reveal_run():
    return reveal(45, 95, 120, 30)


class SlideFeed(Station):
    """Absolute clock of the shuttle. Rows come from the contact experiment."""

    yaw = math.pi / 2  # hood behind the pocket, on the robot side
    prep = (cf.PUSH + cf.RETRACT) / 100
    contact_z = (cf.POCKET_Z + 1000 * THICK) * 0.001

    def __init__(self):
        self.result, self.rows = feeder_run()
        self.cycle = cf.PUSH + cf.RETRACT
        self.push = []  # push[i] sends card i to the pocket and loads card i+1
        self.load = []
        self.second = self.cycle + cf.TURN + 2

    def begin(self, tick):
        self.load.append(tick - self.cycle)

    def request(self, i, tick, last_pick):
        start = tick if i == 0 or i >= INITIAL else last_pick + cf.CLEAR
        if i:
            start = max(start, last_pick + cf.CLEAR, self.push[-1] + self.cycle)
        if i == HOLE:
            start = max(start, self.load[i] + self.second)
        self.push.append(start)
        self.load.append(start)
        return start, start + cf.PUSH + cf.SETTLE

    def card(self, i, tick):
        if tick <= self.load[i]:
            return None
        if i < len(self.push) and tick > self.push[i]:
            j = min(tick - self.push[i], self.cycle)
            row = self.rows[self.second + j - 1][7:14] if i == HOLE else self.rows[j - 1][:7]
        else:
            last = self.second if i == HOLE else self.cycle
            row = self.rows[min(tick - self.load[i], last) - 1][7:14]
        return self.place(np.asarray(row[:3]) * 0.001, row[3:7])

    def shuttle(self, tick):
        for start in [self.load[0], *self.push]:
            if start < tick <= start + self.cycle:
                return self.rows[tick - start - 1][14:16]
        return np.zeros(2)

    def angle(self, tick):
        j = tick - self.load[HOLE] - self.cycle if len(self.load) > HOLE else 0
        return math.pi * ramp(j / cf.TURN)

    def stack(self, tick, j):
        """Depth of waiting card j below the lane."""
        gone = sum(smooth((tick - s - cf.PUSH - 2) / 5) for s in self.load[:j])
        return self.place([-2 * cf.PITCH * 0.001, 0, THICK / 2 - (j - gone) * THICK])

    def turning(self, tick):
        return self.load[HOLE] < tick <= self.push[HOLE]


class LiftFeed(Station):
    prep = 0.0
    contact_z = THICK

    def __init__(self):
        self.jobs = []

    def begin(self, tick):
        pass

    def request(self, i, tick, last_pick):
        job = lf.schedule(i, tick, self.jobs[-1] if self.jobs else None, last_pick)
        self.jobs.append(job)
        return job.start, job.ready

    def card(self, i, tick):
        job = self.jobs[i]
        if tick < job.start:
            return None
        x, z, theta = job.state(tick)
        return self.place([x, 0, z + THICK / 2], lf.cage_pose(theta))

    def stack(self, tick, j):
        gone = sum(smooth((tick - job.start - 10) / 4) for job in self.jobs[:j])
        return self.place(
            [-2 * lf.PITCH, 0, -lf.DEPTH + THICK / 2 - (j - gone) * THICK]
        )

    def turning(self, tick):
        job = self.jobs[HOLE]
        return job.start <= tick <= job.depart

    def height(self, tick, picks, total):
        h = 0.0
        for i, job in enumerate(self.jobs):
            down = round(picks[i] * 100) + 2 if i < len(self.jobs) - 1 else total - lf.LIFT
            h += ramp((tick - job.lift) / lf.LIFT) - ramp((tick - down) / lf.LIFT)
        return h


def compose(acc=NOMINAL, seal_ticks=2, release_ticks=1, layout="slide"):
    if seal_ticks < 1 or release_ticks < 1:
        raise ValueError("Positive vacuum engagement and vent times required")
    data = json.loads(Path("out/cad/replay.json").read_text())
    m, caps = data["meta"], data["captions"]
    marks = m["marks"]
    assert m["fps"] == 100 and special(HOLE + 1, 7)
    src = data.pop("frames")
    old = m["tracked"]
    removed = {"feed", "rotor", "finger_up", "finger_down", "magazine", "follower"}
    keep = [k for k in old if k not in removed]
    m["tracked"] = keep + ["slider"]
    data["geoms"] = [
        g for g in data["geoms"] if g["body"] not in removed and g["body"] != "tool"
    ]
    feed = SlideFeed() if layout == "slide" else LiftFeed()
    m.update(
        slider=True, central=True, passive=False, layout=layout, origin=O.tolist(),
        station_yaw=feed.yaw, robot=ROBOT, flips=[],
    )
    m["shoe"]["pos"] = O[:2].tolist()
    m["shoe"]["stack_top"] = O[2]
    turn = reveal_run()
    assert abs(turn[-1, 10]) > 0.999
    recorded = marks["cleanup_start"]
    first = round(recorded * 100) - 1

    def bodies(f):
        return {n: np.array(f["b"][old.index(n)]) for n in keep}

    initial, target = bodies(src[0]), bodies(src[first])

    def relative(b):
        """Scoop parts seen from the tool, heading removed."""
        a = heading(b["tool"][3:])
        return {
            k: pose(rotate(b[k][:3] - b["tool"][:3], -a), mul(yaw(-a), b[k][3:]))
            for k in TOOLING
        }

    folded = relative(initial)
    # Locate the reveal patch from its settled card. Do not prescribe its trajectory.
    patch = target["c16"][:3] - turn[-1, 7:10]

    def felt(row):
        return pose(row[:3] + patch, row[3:])

    plan = deal_plan()
    goals = {k: target[k] for k in m["cards"]}
    goals["c08"] = felt(turn[0, :7])
    goals["c16"] = felt(turn[0, 7:14])
    contact = O + [0, 0, feed.contact_z + CUP]
    HOME = contact + [0, 0, STROKE]
    frames, picks, released, requests, events, contacts = [], [], [], [], [], []
    placed, starts = {}, []
    marks.update(stage=[], legs=[], ready=[])
    pad, angle, wrist = HOME.copy(), 0.0, WRIST

    def now():
        return len(frames) / 100

    def write(b, ctrl, vac):
        c = {k: v for k, v in ctrl.items() if k not in ("feed", "flip", "clamp")}
        c["vacuum"] = int(vac)
        c["pad"] = round(float(b["tool"][2] - b["pad"][2] + 0.002), 6)
        c["normal"] = round(float(1 - 2 * np.sum(b["c16"][4:6] ** 2)), 5)
        frames.append(
            {
                "t": now() + 0.01,
                "b": np.array([b[k] for k in keep] + [feed.world([0, 0, 0])]),
                "c": c,
            }
        )

    def tick(vac=False, override=None, parts=folded):
        b = {**initial, **placed, **(override or {})}
        tool, a = np.array([*pad[:2], wrist]), angle + CLOCK
        b["tool"] = pose(tool, yaw(a))
        b["pad"] = pose(pad + [0, 0, 0.002], yaw(a))
        for k in TOOLING:
            v = parts[k]
            b[k] = pose(tool + rotate(v[:3], a), mul(yaw(a), v[3:]))
        write(b, src[0]["c"], vac)

    def idle(n):
        for _ in range(n):
            tick()

    def transport(k, card, goal, end_yaw, dealing=True):
        nonlocal pad, angle, wrist
        # Keep the suction point fixed on the carried card.
        offset = pad - card[:3]
        end = goal[:3] + rotate(offset, end_yaw)
        z0 = wrist
        if dealing:
            marks["legs"].append([len(frames), None, k, "out"])
            start = np.r_[pad[:2], HOME[2]]
            motion = list(transfer(start, end, end_yaw, acc))
            for j in range(STROKE_TICKS - LIFT_LEAD):
                # Finish the lift in flight.
                motion[j][0][2] = blend(
                    contact[2], HOME[2], (j + 1 + LIFT_LEAD) / STROKE_TICKS
                )
        else:
            # Local return of the upcard after the on-felt reveal.
            start = pad.copy()
            cruise = np.array([*end[:2], start[2]])
            motion = [
                (
                    blend(start, cruise, i / 13) if i <= 13 else blend(cruise, end, (i - 13) / 19),
                    ramp(i / 32),
                )
                for i in range(1, 33)
            ]
        n = len(motion)
        for i, (pad, u) in enumerate(motion, 1):
            angle = end_yaw * u
            wrist = WRIST if dealing else blend(z0, WRIST, (i - 13) / 19)
            q = mul(yaw(angle), card[3:])
            # Correct sub-degree pickup skew progressively, not by jumping at release.
            dest = goal[3:] * (1 if np.dot(q, goal[3:]) >= 0 else -1)
            q = blend(q, dest, (i - n + 9) / 9)
            tick(True, {k: pose(pad - rotate(offset, angle), q / np.linalg.norm(q))})
        if dealing:
            marks["legs"][-1][1] = len(frames)
        placed[k] = goal
        for _ in range(release_ticks - 1):
            tick(True)
        tick()

    def back(label=None):
        nonlocal pad, angle, wrist
        q0, z0 = angle, wrist
        marks["legs"].append([len(frames), None, label or marks["legs"][-1][2], "back"])
        for pad, u in transfer(pad.copy(), HOME, -q0, acc, returning=True):
            angle = q0 * (1 - u)
            wrist = blend(z0, WRIST, u)
            tick()
        marks["legs"][-1][1] = len(frames)

    def serve(i):
        nonlocal pad
        k = plan[i][0]
        trigger = round(100 * requests[-1]) if i >= INITIAL else len(frames)
        start, ready = feed.request(i, trigger, round(picks[-1] * 100) if picks else 0)
        starts.append(start)
        marks["stage"].append(start / 100)
        marks["ready"].append(ready / 100)
        # The cup lands one tick after both the arm and the card have stopped.
        # Its descent overlaps the end of the return or the feed itself.
        touch = max(len(frames), ready) + 1
        contacts.append(touch)
        pad = HOME.copy()
        idle(touch - len(frames))
        for j in range(STROKE_TICKS):
            f = frames[touch - 1 - j]["b"]
            f[keep.index("pad")][2] = (
                blend(HOME, contact, (STROKE_TICKS - j) / STROKE_TICKS)[2] + 0.002
            )
            frames[touch - 1 - j]["c"]["pad"] = round(
                float(f[keep.index("tool")][2] - f[keep.index("pad")][2] + 0.002), 6
            )
        pad = contact.copy()
        card = feed.card(i, touch)
        for _ in range(seal_ticks):
            tick(True, {k: card})
        picks.append(now())
        for j in range(1, LIFT_LEAD + 1):
            pad = blend(contact, HOME, j / STROKE_TICKS)
            held = pose(card[:3] + [0, 0, pad[2] - contact[2]], card[3:])
            tick(True, {k: held})
        # Card faces are point symmetric. Take the quarter or half turn that
        # matches the recorded target pose.
        end_yaw = plan[i][3] + (math.pi / 2 if feed.yaw == 0 else 0)
        q = mul(yaw(end_yaw), card[3:])
        if abs(np.dot(q, goals[k][3:])) < 0.7:
            end_yaw -= math.pi
        transport(k, held, goals[k], end_yaw)
        released.append(now())

    idle(30)
    feed.begin(len(frames))
    marks["deal_start"] = now()
    for i in range(INITIAL):
        serve(i)
        back()
    idle(35)
    decide = now()
    for seat, action, draw in round_plan()[1]:
        idle(32)
        events.append({"t": now(), "seat": seat, "action": action, "draw": draw})
        if draw is not None:
            requests.append(now())
            serve(draw)
            back()
    opening = now()
    approach = patch + turn[0, 14:17]
    for pad, u in transfer(HOME, approach, 0, acc):
        tick()
    marks["turn_start"] = now()
    for j, row in enumerate(turn):
        pad = patch + row[14:17]
        wrist = WRIST + 0.086 * ramp(j / 16)
        a, b = felt(row[:7]), felt(row[7:14])
        if "visible" not in marks and 1 - 2 * sum(b[4:6] ** 2) > 0:
            marks["visible"] = now()
        tick(j >= 3, {"c08": a, "c16": b})
    placed["c16"] = b
    transport("c08", a, target["c08"], 0, False)
    marks["reveal"] = now()
    requests.append(now())
    back("c08-reveal")
    serve(18)
    settle = now()
    marks["dealt"] = len(frames)

    def travel(end, end_z, end_ext, end_heading, count, lift, before, after):
        """Slow joint move outside the timed deal. `before`/`after` give scoop parts."""
        nonlocal pad, angle, wrist
        a, b = joints(pad), joints(end)
        h0, z0, e0 = angle + CLOCK, wrist, wrist - pad[2]
        n = max(count, profile(a, b, end_heading - h0, acc)[0])
        for i in range(1, n + 1):
            u = float(s_curve(i / n, 0.4)[0])
            xy = forward(a + (b - a) * u)
            wrist = blend(blend(z0, z0 + lift, i / n * 4), end_z, (i / n - 0.55) / 0.45)
            pad = np.array([*xy, wrist - blend(e0, end_ext, i / n)])
            angle = blend(h0, end_heading, i / n) - CLOCK
            yield before, after, i / n

    # Wait for the payout at the start of the sweep, scoop open above the felt.
    join = first + 1 + SWEEP_JOIN
    entry = bodies(src[join - 1])
    opened = relative(entry)

    def mix(a, b, t):
        out = {}
        for k in TOOLING:
            q = blend(a[k][3:], b[k][3:] * (1 if a[k][3:] @ b[k][3:] >= 0 else -1), t)
            out[k] = pose(blend(a[k][:3], b[k][:3], t), q / np.linalg.norm(q))
        return out

    ext = entry["tool"][2] - (entry["pad"][2] - 0.002)
    for a, b, u in travel(
        entry["tool"][:3], entry["tool"][2], ext, heading(entry["tool"][3:]), 60, 0.06,
        folded, opened,
    ):
        tick(parts=mix(a, b, (u - 0.25) / 0.6))
    for _ in range(40):
        tick(parts=opened)
    cleanup = now()
    dt = cleanup - join / 100
    for key in ("gate_open", "gate_close", "dump"):
        marks[key] += dt
    marks["arc"] = [v + dt for v in marks["arc"]]
    marks["cleanup_start"] = cleanup
    stop = round((marks["dump"] - dt) * 100) + 2
    for f in src[join:stop]:
        write(bodies(f), f["c"], False)
    # Refold and unwind J4 over a clear zone while the bin settles.
    last = bodies(src[stop - 1])
    track = [heading(np.array(f["b"][old.index("tool")][3:])) for f in src[join - 1 : stop]]
    pad = last["tool"][:3] - [0, 0, ext]
    wrist = last["tool"][2]
    angle = float(np.unwrap(track)[-1]) - CLOCK
    shut = relative(last)
    marks["park"] = now()
    k = stop
    for a, b, u in travel(HOME, WRIST, WRIST - HOME[2], CLOCK, 120, 0.05, shut, folded):
        bed = bodies(src[min(k, len(src) - 1)])
        placed.update({c: bed[c] for c in [*m["cards"], "liner"]})
        tick(parts=mix(a, b, (u - 0.1) / 0.6))
        k += 1
    idle(20)
    marks.update(
        turn=marks.pop("visible"), settle=settle, picks=picks, decisions=events,
        requests=requests, end=now(), contact=[t / 100 for t in contacts],
    )
    m["release"] = released

    # Overlay the feeder on the same clock.
    total = len(frames)
    lane = keep.index
    for i, k in enumerate(m["cards"]):
        begin = feed.load[i] if layout == "slide" else feed.jobs[i].start - 1
        for t in range(1, contacts[i] + 1):
            frames[t - 1]["b"][lane(k)] = (
                feed.stack(t, i) if t <= begin else feed.card(i, t)
            )
    points, turns = [], []
    for t, f in enumerate(frames, 1):
        if layout == "slide":
            x, z = feed.shuttle(t)
            f["b"][-1] = feed.world([(cf.PAWL_HOME + x) * 0.001, 0, z * 0.001])
            f["c"]["slide"] = round(x * 0.001, 6)
            f["c"]["cassette"] = round(feed.angle(t), 5)
        else:
            h = feed.height(t, picks, total)
            f["b"][-1] = feed.world([0, 0, lf.DEPTH * (h - 1)])
            f["c"]["slide"] = round(h * lf.DEPTH, 6)
        v = f["b"][lane("c16")]
        f["c"]["normal"] = round(float(1 - 2 * np.sum(v[4:6] ** 2)), 5)
        if feed.turning(t):
            rot = np.empty(9)
            mj.mju_quat2Mat(rot, v[3:])
            shape = cf.PRINT if layout == "slide" else cf.CORNERS
            pts = shape[:, [1, 0, 2]] @ rot.reshape(3, 3).T / 1000 + v[:3] - O
            points.append(pts)
            turns.append(f["c"].get("cassette", 0))
    points = np.array(points)
    m["timing"].update(
        deal_cycles=[
            round(t - s, 4)
            for s, t in zip([marks["deal_start"]] + released[:15] + requests, released)
        ],
        prep=feed.prep, seal=seal_ticks / 100, vent=release_ticks / 100,
        cleanup_total=round(marks["dump"] - cleanup, 3),
        clear=round(m["timing"]["clear"] - SWEEP_JOIN / 100, 3),
        motion=audit(frames, m),
    )
    tm, motion = m["timing"], m["timing"]["motion"]
    if layout == "slide":
        marks["push"], marks["load"] = feed.push, feed.load
        marks["half_start"] = (feed.load[HOLE] + feed.cycle) / 100
        marks["turn_ticks"] = cf.TURN
        tm["feeder"] = feed.result
        hidden = cf.hidden(points[..., [1, 0, 2]] * [1000, -1000, 1000], turns, O)
        head = {
            "name": "Mekik ve döner kaset",
            "ok": feed.result["ok"],
            "detail": f"MuJoCo teması · 15. kart {np.hypot(*feed.result['a'][:2]):.2f} mm, 16. kart {np.hypot(*feed.result['b'][:2]):.2f} mm sapma · en yüksek nokta {feed.result['peak']:.1f} mm.",
        }
    else:
        marks["feed"] = [vars(j) for j in feed.jobs]
        marks["half_start"] = feed.jobs[HOLE].center / 100
        marks["turn_ticks"] = lf.TURN
        hidden = lf.sightline(points.reshape(-1, 3), O)
        head = {
            "name": "İki konumlu besleme",
            "ok": all(j.ready < t for j, t in zip(feed.jobs, contacts)),
            "detail": "Tek deste, kapalı döner kaset ve 82 mm asansör. Hareketler kinematik.",
        }
    bounds = [0, marks["half_start"], decide, opening, marks["reveal"], settle, cleanup]
    bounds += [v["t0"] + dt for v in caps[7:]]
    bounds[-1] = max(bounds[-1], marks["park"])
    for i, c in enumerate(caps):
        c.update(t0=bounds[i], t1=bounds[i + 1] if i < len(caps) - 1 else marks["end"])
    m["duration"] = marks["end"]
    texts = {
        "slide": (
            "Mekik tek strokta sıradaki kartı yuvaya, arkasındakini kapalı kasete iter. Vantuz iner, 30 mm kaldırır ve kalkış uçuşta tamamlanır.",
            "15. kart yuvadayken kaset 16. kartı kapalı kutunun içinde 180° çevirir. Robot beklemez.",
        ),
        "lift": (
            "Tek deste masanın altında. Asansör kartı keçe hizasına getirir. Vantuz 30 mm kaldırır ve kalkış uçuşta tamamlanır.",
            "15. kart alınırken kapalı kanaldaki kaset 16. kartı çevirir. Boşalan asansör kartı sırtı yukarı getirir.",
        ),
    }[layout]
    caps[0].update(text=texts[0])
    caps[1].update(title="2 · 15 → 16", text=texts[1])
    caps[3].update(
        text="Vantuz açık 6♦ kartını kenarından kaldırır. Üstündeki 10♣ temasla dönerek açılır. Kol 6♦ kartını geri bırakır."
    )
    caps[-1].update(text="Kapak kapanır. Kol besleme noktasına döner.")
    for f in frames:
        f["b"] = f["b"].round(7).tolist()
    stroke = np.ptp([f["c"]["pad"] for f in frames])
    from .load_check import verify

    data["frames"] = frames
    loads = tm["loads"] = verify(data)
    use = np.array(motion["deal_speed"]) / motion["catalogue"]
    full = np.array(motion["full_speed"]) / motion["catalogue"]
    data["checks"] = [
        head,
        {
            "name": "Kapalı kartın görüşü",
            "ok": hidden,
            "detail": "16. kart kaset içindeyken kart köşelerinden dört kamera mesafesine ışın testi.",
        },
        {
            "name": "Vantuz stroku",
            "ok": bool(stroke <= 0.0508),
            "detail": f"Tüm turda göreli hareket {stroke * 1000:.2f} mm. Katalog stroku 50,8 mm.",
        },
        {
            "name": "Kart taşıma kuvveti",
            "ok": loads["ok"],
            "detail": f"MuJoCo ters dinamik · en yüksek yatay talep {loads['shear_N']:.3f} N. Vakum ve sürtünme varsayımlıdır.",
        },
        {
            "name": "8 → 16 masada açma",
            "ok": bool(turn[-1, 10] ** 2 > 0.999),
            "detail": "30 mm bindirme · tek MuJoCo koşulu · rijit kartlar.",
        },
        {
            "name": "19 kart dağıtıldı",
            "ok": len(released) == 19,
            "detail": "İki tur, hit, double ve krupiye çekişi. Taşıma hareketleri kinematik.",
        },
        {
            "name": f"{ROBOT} eksen hızları",
            "ok": motion["speed_ok"],
            "detail": "Katalog sınırına oran, J1/J2/J3/J4 · dağıtım "
            + "/".join(f"%{100 * v:.0f}" for v in use)
            + " · tüm tur "
            + "/".join(f"%{100 * v:.0f}" for v in full)
            + f". Uç ivmesi {motion['tcp_accel']:.0f} m/s².",
        },
        {
            "name": "Dağıtım < 650 ms",
            "ok": max(tm["deal_cycles"]) < 0.65
            and sum(tm["deal_cycles"][:INITIAL]) + tm["prep"] < 10.4,
            "detail": "Komut zaman çizelgesi. Kolun gerçek çevrim süresi doğrulanmadı.",
        },
        {
            "name": "Süpürme ve boşaltma < 5 s",
            "ok": loads["bin_count"] == 19 and tm["cleanup_total"] < 5,
            "detail": "Kart temasları önceki MuJoCo kaydından. Kol süpürme başlangıcında bekler. Yeni uçla tekrar ölçülmedi.",
        },
    ]
    return data


def main():
    for layout in sys.argv[1:] or LAYOUTS:
        data = compose(layout=layout)
        tm = data["meta"]["timing"]
        print(
            layout, len(data["frames"]), "kare · en yavaş", max(tm["deal_cycles"]),
            "s · 16 kart", round(sum(tm["deal_cycles"][:16]) + tm["prep"], 2), "s · temizlik",
            tm["cleanup_total"], "s",
        )
        for c in data["checks"]:
            print("  ", "✓" if c["ok"] else "✗", c["name"], "·", c["detail"])
        Path("out/cad", LAYOUTS[layout]).write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        )


if __name__ == "__main__":
    main()
