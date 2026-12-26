"""Compose contact runs and kinematic transfers in the original 100 Hz table timeline."""

import itertools
import json
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from .central_feed import (
    COLD,
    DEPTH,
    LIFT,
    PITCH,
    STROKE_TICKS,
    THICK,
    TURN,
    cage_pose,
    schedule,
    sightline,
)
from .joint_path import NOMINAL, audit, transfer
from .reveal import reveal
from .round_plan import HOLE, INITIAL, round_plan
from .run_scenario import deal_plan
from .slider import ramp, special

O = np.array([0.0, 0.150, 0.0])
HOME = O + [0, 0, THICK + 0.002 + 0.030]
WRIST = 0.092
CLOCK = -math.pi / 3
VIA = np.array([-0.27, 0.17, 0.245])


def yaw(a):
    return np.array([math.cos(a / 2), 0, 0, math.sin(a / 2)])


def mul(q, r):
    a = np.empty(4)
    mj.mju_mulQuat(a, np.asarray(q, float), np.asarray(r, float))
    return a


def rotate(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], v[2]])


def blend(a, b, t):
    return a + (b - a) * ramp(t)


def path(t, *points):
    for (i, a), (j, b) in itertools.pairwise(points):
        if t <= j:
            return blend(a, b, (t - i) / (j - i))
    return points[-1][1]


def pose(x, q=None):
    return np.r_[x, yaw(0) if q is None else q]


def compose(acc=NOMINAL, optimize=True, seal_ticks=2, release_ticks=1):
    if seal_ticks < 1 or release_ticks < 1:
        raise ValueError("Positive vacuum engagement and vent times required")
    data = json.loads(Path("out/cad/replay.json").read_text())
    m = data["meta"]
    marks = m["marks"]
    caps = data["captions"]
    assert m["fps"] == 100 and special(HOLE + 1, 7)
    src = data.pop("frames")
    base = src[0]
    old = m["tracked"]
    removed = {"feed", "rotor", "finger_up", "finger_down", "magazine", "follower"}
    keep = [k for k in old if k not in removed]
    m["tracked"] = keep + ["slider"]
    data["geoms"] = [
        g for g in data["geoms"] if g["body"] not in removed and g["body"] != "tool"
    ]
    m["slider"] = True
    m["central"] = True
    m["passive"] = False
    m["origin"] = O.tolist()
    m["shoe"]["pos"] = O[:2].tolist()
    m["shoe"]["stack_top"] = O[2] - DEPTH + THICK
    m["flips"] = []
    turn = reveal(45, 95, 120, 30)
    assert abs(turn[-1, 10]) > 0.999
    original = round(marks["cleanup_start"] * 100) - 1

    def bodies(f):
        return {n: np.array(f["b"][old.index(n)]) for n in keep}

    target = bodies(src[original])
    # Locate the reveal patch from its settled card. Do not prescribe its trajectory.
    patch = target["c16"][:3] - turn[-1, 7:10]

    def felt(row):
        return pose(row[:3] + patch, row[3:])

    plan = deal_plan()
    goals = {k: target[k] for k in m["cards"]}
    goals["c08"] = felt(turn[0, :7])
    goals["c16"] = felt(turn[0, 7:14])
    initial = bodies(base)
    # Reserve cards stay in the mounted deck until their feed window.
    for j, k in enumerate(m["cards"]):
        initial[k] = pose(
            O + [-2 * PITCH, 0, -DEPTH + THICK / 2 - j * THICK], yaw(-math.pi / 2)
        )
    frames = []
    picks = []
    released = []
    requests = []
    events = []
    placed = {}
    marks["stage"] = []
    marks["legs"] = []
    slide = O + [0, 0, -DEPTH]
    feeds = []
    pad = HOME.copy()
    angle = 0.0
    wrist = WRIST

    def tick(vac=False, override=None):
        b = dict(initial)
        b.update(placed)
        if override:
            b.update(override)
        tool = np.array([*pad[:2], wrist])
        q = yaw(angle + CLOCK)
        b["tool"] = pose(tool, q)
        b["pad"] = pose(pad + [0, 0, 0.002], q)
        b["slider"] = pose(slide)
        for k in ["scoop", "roller", "guide", "feeder", "presser", "trapdoor"]:
            v = initial[k]
            b[k] = pose(
                tool + rotate(v[:3] - initial["tool"][:3], angle + CLOCK), mul(q, v[3:])
            )
        write(b, base["c"], vac)

    def write(b, ctrl, vac):
        c = {k: v for k, v in ctrl.items() if k not in ("feed", "flip", "clamp")}
        c["vacuum"] = int(vac)
        c["pad"] = round(float(b["tool"][2] - b["pad"][2] + 0.002), 6)
        c["slide"] = round(float(b["slider"][2] + DEPTH), 6)
        c["normal"] = round(float(1 - 2 * np.sum(b["c16"][4:6] ** 2)), 5)
        frames.append(
            {
                "t": now() + 0.01,
                "b": np.array([b[k] for k in m["tracked"]]).round(7).tolist(),
                "c": c,
            }
        )

    def now():
        return len(frames) / 100

    def idle(n):
        for _ in range(n):
            tick()

    def transport(k, card, goal, endYaw, dealing=True):
        nonlocal pad, angle, wrist
        # Keep the suction point fixed on the carried card.
        offset = pad - card[:3]
        end = goal[:3] + rotate(offset, endYaw)
        start = pad.copy()
        z0 = wrist
        if dealing:
            marks["legs"].append([len(frames), None, k, "out"])
            motion = list(transfer(start, end, endYaw, acc, optimize=optimize))
        else:
            # Local return of the upcard after the on-felt reveal.
            cruise = np.array([*end[:2], start[2]])
            motion = [
                (path(i, (0, start), (13, cruise), (32, end)), ramp(i / 32))
                for i in range(1, 33)
            ]
        duration = len(motion)
        for i, (pad, u) in enumerate(motion, 1):
            angle = endYaw * u
            wrist = WRIST if dealing else blend(z0, WRIST, (i - 13) / 19)
            p = pad - rotate(offset, angle)
            q = mul(yaw(angle), card[3:])
            # Correct sub-degree pickup skew progressively, not by jumping at release.
            dest = goal[3:] * (1 if np.dot(q, goal[3:]) >= 0 else -1)
            q = blend(q, dest, (i - duration + 9) / 9)
            tick(True, {k: pose(p, q / np.linalg.norm(q))})
        if dealing:
            marks["legs"][-1][1] = len(frames)
        placed[k] = goal
        for _ in range(release_ticks - 1):
            tick(True)
        tick()

    def back(label=None):
        nonlocal pad, angle, wrist
        start = pad.copy()
        q0 = angle
        z0 = wrist
        marks["legs"].append([len(frames), None, label or marks["legs"][-1][2], "back"])
        for pad, u in transfer(
            start, HOME, -q0, acc, returning=True, optimize=optimize
        ):
            angle = q0 * (1 - u)
            wrist = z0 + (WRIST - z0) * u
            tick()

        marks["legs"][-1][1] = len(frames)

    def serve(i):
        nonlocal pad
        k = plan[i][0]
        trigger = round(100 * requests[-1]) if i >= INITIAL else len(frames)
        job = schedule(
            i,
            trigger,
            feeds[-1] if feeds else None,
            round(picks[-1] * 100) if picks else None,
        )
        feeds.append(job)
        marks["stage"].append(job.start / 100)
        if i == HOLE:
            marks["half_start"] = job.center / 100
        # Wait for the vertical stop. Feed is composited below from the
        # same absolute clock, including any overlap with the previous arm leg.
        idle(max(0, job.ready - len(frames)))
        q = mul(cage_pose(math.pi if job.flip else 0), yaw(-math.pi / 2))
        card = pose(O + [0, 0, THICK / 2], q)
        contact = O + [0, 0, 0.002 + THICK]
        for j in range(1, STROKE_TICKS + 1):
            pad = blend(HOME, contact, j / STROKE_TICKS)
            tick(False, {k: card})
        for _ in range(seal_ticks):
            tick(True, {k: card})
        picks.append(now())
        for j in range(1, STROKE_TICKS + 1):
            pad = blend(contact, HOME, j / STROKE_TICKS)
            held = pose(pad - [0, 0, 0.002 + THICK / 2], q)
            tick(True, {k: held})
        transport(
            k, held, goals[k], plan[i][3] + (-math.pi / 2 if job.flip else math.pi / 2)
        )
        released.append(now())
        back()

    idle(30)
    marks["deal_start"] = now()
    for i in range(INITIAL):
        serve(i)
    idle(35)
    decide = now()
    for seat, action, draw in round_plan()[1]:
        idle(32)
        events.append({"t": now(), "seat": seat, "action": action, "draw": draw})
        if draw is not None:
            requests.append(now())
            serve(draw)
    opening = now()
    approach = patch + turn[0, 14:17]
    for pad, u in transfer(HOME, approach, 0, acc, optimize=optimize):
        wrist = WRIST
        tick()
    marks["turn_start"] = now()
    for j, row in enumerate(turn):
        pad = patch + row[14:17]
        wrist = WRIST + 0.086 * ramp(j / 16)
        a = felt(row[:7])
        b = felt(row[7:14])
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
    # Hand over to the existing measured sweep, including the live gate and bin.
    for i in range(1, 101):
        pad = path(
            i,
            (0, HOME),
            (25, HOME + [0, 0, 0.18]),
            (55, VIA),
            (100, target["pad"][:3] - [0, 0, 0.002]),
        )
        angle = -CLOCK * ramp(i / 40)
        wrist = pad[2] + blend(WRIST - HOME[2], 0.059, i / 100)
        tick()
    cleanup = now()
    dt = cleanup - marks["cleanup_start"]
    for key in ("cleanup_start", "gate_open", "gate_close", "dump", "park", "end"):
        marks[key] += dt
    marks["arc"] = [v + dt for v in marks["arc"]]
    marks.update(
        turn=marks.pop("visible"),
        settle=settle,
        picks=picks,
        decisions=events,
        requests=requests,
    )
    m["release"] = released
    starts = [
        0,
        marks["half_start"],
        decide,
        opening,
        marks["reveal"],
        settle,
        cleanup,
    ] + [v["t0"] + dt for v in caps[7:]]
    for i, c in enumerate(caps):
        c.update(t0=starts[i], t1=starts[i + 1] if i < 11 else marks["end"])
    caps[0].update(
        text="Tek deste masanın altında. Asansör kartı keçe hizasına getirir. Vantuz 30 mm kalkar ve kol doğrudan hedefe gider."
    )
    caps[1].update(
        title="2 · 15 → 16",
        text="15. kart alınırken kapalı kanaldaki kaset 16. kartı çevirir. Boşalan asansör kartı sırtı yukarı getirir.",
    )
    caps[3].update(
        text="Vantuz açık 6♦ kartını kenarından kaldırır. Üstündeki 10♣ temasla dönerek açılır. Kol 6♦ kartını geri bırakır."
    )
    caps[-1].update(text="Kapak kapanır. Kol hazırlama istasyonuna döner.")
    for f in src[original + 1 :]:
        b = bodies(f)
        b["slider"] = pose(slide)
        write(b, f["c"], False)
    # Rewind one revolution in a clear zone with the cup retracted.
    # Otherwise the return to the new pickup position winds J4 past -360°.
    parked = b["tool"][:3]
    safe = np.array([-0.405, 0.208, 0.325])
    for i in range(1, 151):
        xyz = path(
            i,
            (0, parked),
            (25, safe),
            (106, safe),
            (126, np.array([0.0, 0.15, 0.325])),
            (150, [*HOME[:2], WRIST]),
        )
        rewind = math.tau * ramp((i - 25) / 81) + CLOCK * ramp((i - 106) / 44)
        final = b.copy()
        for k in [
            "tool",
            "pad",
            "scoop",
            "roller",
            "guide",
            "feeder",
            "presser",
            "trapdoor",
        ]:
            final[k] = pose(
                xyz + rotate(b[k][:3] - parked, rewind), mul(yaw(rewind), b[k][3:])
            )
        final["pad"][2] = xyz[2] - blend(0.059, WRIST - HOME[2], (i - 126) / 24) + 0.002
        write(final, f["c"], False)
    m["duration"] = marks["end"] = caps[-1]["t1"] = now()
    m["timing"]["deal_cycles"] = [
        round(t - s, 4)
        for s, t in zip([marks["deal_start"]] + released[:15] + requests, released)
    ]
    metrics = audit(frames, m)
    m["timing"]["motion"] = metrics
    m["timing"]["prep"] = COLD / 100
    m["timing"]["seal"] = seal_ticks / 100
    m["timing"]["vent"] = release_ticks / 100
    xy, z, j4 = metrics["speed"][:3]
    marks["feed"] = [vars(job) for job in feeds]
    marks["turn_ticks"] = TURN
    # Spring follower indexes the remaining stack once the top card has
    # cleared the deck. Account for the 19 separate bodies in the magazine.
    for i, job in enumerate(feeds):
        idx = keep.index(m["cards"][i])
        for t in range(1, job.start):
            advance = sum(ramp((t - prev.start - 10) / 4) for prev in feeds[:i])
            frames[t - 1]["b"][idx][2] += THICK * advance
    # The elevator drops only after the cup has carried the previous card
    # clear. Empty between requests, flush once the last hand is complete.
    for i, job in enumerate(feeds):
        idx = keep.index(m["cards"][i])
        end = round(picks[i] * 100)
        for t in range(job.start, end + 1):
            x, zc, theta = job.state(t)
            q = mul(cage_pose(theta), yaw(-math.pi / 2))
            f = frames[t - 1]
            f["b"][idx] = pose(O + [x, 0, zc + THICK / 2], q).tolist()
            if i == HOLE:
                f["c"]["normal"] = math.cos(theta)
        for t in range(
            job.lift, (end + 2 + LIFT + 1 if i < len(feeds) - 1 else len(frames) + 1)
        ):
            h = ramp((t - job.lift) / LIFT)
            if i < len(feeds) - 1:
                h -= ramp((t - end - 2) / LIFT)
            if i == len(feeds) - 1:
                h -= ramp((t - len(frames) + LIFT) / LIFT)
            f = frames[t - 1]
            f["b"][-1] = pose(O + [0, 0, DEPTH * (h - 1)]).tolist()
            f["c"]["slide"] = h * DEPTH
    from .slider import CORNERS

    corners = []
    job = feeds[HOLE]
    for f in frames[job.start - 1 : job.depart]:
        v = np.array(f["b"][keep.index("c16")])
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, v[3:7])
        corners.append(CORNERS[:, [1, 0, 2]] @ rot.reshape(3, 3).T / 1000 + v[:3] - O)
    shielded = sightline(np.vstack(corners), O)
    stroke = np.ptp([f["c"]["pad"] for f in frames])
    from .load_check import verify

    data["frames"] = frames
    loads = verify(data)
    m["timing"]["loads"] = loads
    data["checks"] = [
        {
            "name": "İki konumlu besleme",
            "ok": all(
                j.ready <= round(t * 100) - STROKE_TICKS - seal_ticks
                for j, t in zip(feeds, picks)
            ),
            "detail": "Tek deste, kapalı döner kaset ve 82 mm asansör. Hareketler kinematik.",
        },
        {
            "name": "Kapalı kartın görüşü",
            "ok": shielded,
            "detail": "Dönüş boyunca kart köşelerinden dört kamera mesafesine ışın testi.",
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
            "name": "Epson PTP hızları · dağıtım",
            "ok": metrics["speed_ok"],
            "detail": f"100 Hz tepe değerleri · XY {xy:.2f} m/s · Z {z:.2f} m/s · J4 {math.degrees(j4):.0f}°/s. İvme sınırları varsayımsal.",
        },
        {
            "name": "Dağıtım < 650 ms",
            "ok": max(m["timing"]["deal_cycles"]) < 0.65
            and sum(m["timing"]["deal_cycles"][:INITIAL]) < 10.4,
            "detail": "Komut zaman çizelgesi. Kolun gerçek çevrim süresi doğrulanmadı.",
        },
        {
            "name": "Süpürme ve boşaltma",
            "ok": loads["bin_count"] == 19,
            "detail": "Önceki MuJoCo kaydından 19 kartlık temizleme bölümü. Yeni uçla tekrar ölçülmedi.",
        },
    ]
    return data


if __name__ == "__main__":
    data = compose()
    print(
        len(data["frames"]), data["meta"]["timing"], data["meta"]["marks"]["half_start"]
    )
    print(data["checks"])
    Path("out/cad/integrated.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    )
