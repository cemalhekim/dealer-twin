"""Compose contact runs and kinematic transfers in the original 100 Hz table timeline."""

import json, math
from pathlib import Path
import mujoco as mj
import numpy as np
from .slider import ramp, run, special
from .reveal import reveal
from .round_plan import HOLE, INITIAL, round_plan
from .run_scenario import deal_plan
from .scene import CARD
from .joint_path import transfer, NOMINAL, ease, audit

O = np.array([-0.485, -0.26, 0.028])
# Edge mount behind dealer apron. Tool reference to cup centre is variable.
HOME = O + np.array([0.045, 0, 0.11015])
EXIT = HOME + [0, 0, 0.01]
VIA = np.array([-0.27, 0.17, 0.14])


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
    for (i, a), (j, b) in zip(points, points[1:]):
        if t <= j:
            return blend(a, b, (t - i) / (j - i))
    return points[-1][1]


def pose(x, q=None):
    return np.r_[x, yaw(0) if q is None else q]


def local(row):
    return pose(O + row[:3] * 0.001, mul(row[3:7], yaw(-math.pi / 2)))


def compose(acc=NOMINAL):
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
    m["passive"] = False
    m["origin"] = O.tolist()
    m["shoe"]["pos"] = O[:2].tolist()
    m["shoe"]["stack_top"] = O[2] + 0.003
    m["flips"] = []
    station, raw = run(record=True)
    assert station["ok"]
    feed = np.array(raw)[::2]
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
        initial[k] = pose(O + [-0.138, 0, 0.00285 - j * CARD["t"]], yaw(-math.pi / 2))
    frames = []
    picks = []
    released = []
    requests = []
    events = []
    placed = {}
    marks["stage"] = []
    marks["legs"] = []
    slide = np.array([-0.1834, 0, 0.00402]) + O
    pad = HOME.copy()
    angle = 0.0
    wrist = 0.325

    def tick(vac=False, override=None):
        b = dict(initial)
        b.update(placed)
        if override:
            b.update(override)
        tool = np.array([*pad[:2], wrist])
        q = yaw(angle)
        b["tool"] = pose(tool, q)
        b["pad"] = pose(pad + [0, 0, 0.002], q)
        b["slider"] = pose(slide)
        for k in ["scoop", "roller", "guide", "feeder", "presser", "trapdoor"]:
            v = initial[k]
            b[k] = pose(
                tool + rotate(v[:3] - initial["tool"][:3], angle), mul(q, v[3:])
            )
        write(b, base["c"], vac)

    def write(b, ctrl, vac):
        c = {k: v for k, v in ctrl.items() if k not in ("feed", "flip", "clamp")}
        c["vacuum"] = int(vac)
        c["pad"] = round(float(b["tool"][2] - b["pad"][2] + 0.002), 6)
        c["slide"] = round(float(b["slider"][0] - O[0] + 0.001), 6)
        c["normal"] = round(float(1 - 2 * np.sum(b["c16"][4:6] ** 2)), 5)
        frames.append(
            dict(
                t=now() + 0.01,
                b=np.array([b[k] for k in m["tracked"]]).round(7).tolist(),
                c=c,
            )
        )

    def now():
        return len(frames) / 100

    def idle(n):
        for _ in range(n):
            tick()

    def transport(k, card, goal, endYaw, dealing=True):
        nonlocal pad, angle, wrist
        # The suction point stays fixed on the card, including the offset on J♦.
        offset = pad - card[:3]
        end = goal[:3] + rotate(offset, endYaw)
        start = pad.copy()
        z0 = wrist
        if dealing:
            marks["legs"].append([len(frames), None, k, "out"])
            motion = list(transfer(start, end, endYaw, acc))
        else:
            # Local return of the upcard after the on-felt reveal.
            cruise = np.array([*end[:2], 0.108])
            motion = [(path(i, (0, start), (21, cruise), (32, end)), ramp(i / 32))
                      for i in range(1, 33)]
        duration = len(motion)
        for i, (pad, u) in enumerate(motion, 1):
            angle = endYaw * u
            wrist = z0 + (0.201 - z0) * u
            p = pad - rotate(offset, angle)
            q = mul(yaw(angle), card[3:])
            # Correct sub-degree pickup skew progressively, not by jumping at release.
            dest = goal[3:] * (1 if np.dot(q, goal[3:]) >= 0 else -1)
            q = blend(q, dest, (i - duration + 9) / 9)
            tick(True, {k: pose(p, q / np.linalg.norm(q))})
        if dealing:
            marks["legs"][-1][1] = len(frames)
        placed[k] = goal
        tick()

    def back(label=None):
        nonlocal pad, angle, wrist
        start = pad.copy()
        q0 = angle
        z0 = wrist
        marks["legs"].append([len(frames), None, label or marks["legs"][-1][2], "back"])
        for pad, u in transfer(start, HOME, -q0, acc, returning=True):
            angle = q0 * (1 - u)
            wrist = z0 + (0.325 - z0) * u
            tick()

        marks["legs"][-1][1] = len(frames)

    def stage(k):
        nonlocal slide
        s0 = slide
        # Withdraw above the deck. Upstream singulation is a timed input.
        for i in range(1, 14):
            slide = path(
                i,
                (0, s0),
                (3, s0 + [0, 0, 0.006]),
                (10, O + [-0.1834, 0, 0.01002]),
                (13, O + [-0.1834, 0, 0.00402]),
            )
            tick()
        for i in range(1, 26):
            d = ramp(i / 25) * 0.0941
            slide = O + [d - 0.1834, 0, 0.00402]
            tick(False, {k: pose(O + [d - 0.138, 0, 0.00315], yaw(-math.pi / 2))})

    def parallel(k, start, extra=None):
        # The previous open card has already cleared the chute. Overlay
        # only cartridge motion; preserve the wrist, pad and previous card.
        prep = frames[start:]
        # Do not reuse the blade until the previous pickup clears it.
        earliest = round(picks[-1] * 100) + 3 if picks else 0
        n = min(len(prep), start - earliest)
        assert n > 0
        del frames[start:]
        marks["stage"][-1] -= n / 100
        for dest, part in zip(frames[-n:], prep):
            dest["b"][keep.index(k)] = part["b"][keep.index(k)]
            dest["b"][-1] = part["b"][-1]
            dest["c"]["slide"] = part["c"]["slide"]
            if extra:
                dest["b"][keep.index(extra)] = part["b"][keep.index(extra)]
                dest["c"]["normal"] = part["c"]["normal"]
        frames.extend(prep[n:])
        return n

    def take(k, card):
        nonlocal pad
        start = pad.copy()
        goal = card[:3] + [0, 0, 0.00215]
        above = np.array([*goal[:2], start[2]])
        for i in range(1, 15):
            pad = path(i, (0, start), (2, above), (14, goal))
            tick(False, {k: card})
        picks.append(now())
        for i in range(1, 13):
            pad = goal + np.array([0, 0, 0.110 * ease(i / 12)])
            tick(True, {k: pose(pad - [0, 0, 0.00215], card[3:])})
        return pose(pad - [0, 0, 0.00215], card[3:])

    def serve(i):
        nonlocal pad, slide
        k = plan[i][0]
        marks["stage"].append(now() + 0.13 if i != HOLE else marks["half_start"])
        prep = len(frames)
        if i != HOLE:
            stage(k)
        if i == HOLE - 1:
            # Feed both cards while 14 is in flight. Preserve the measured
            # 15/16 contact sequence, including the final vacuum approach.
            for row in feed[:80]:
                slide = O + row[14:17] * 0.001
                tick(False, {k: local(row[:7]), "c16": local(row[7:14])})
            parallel(k, prep, "c16")
            marks["half_start"] = now() - .80
            for j, row in enumerate(feed[80:157], 80):
                a = local(row[:7])
                b = local(row[7:14])
                slide = O + row[14:17] * 0.001
                pad = blend(HOME, O + row[17:20] * 0.001, (j - 80) / 5)
                if j == 110:
                    picks.append(now())
                tick(j >= 110, {k: a, "c16": b})
            # The second push runs in parallel with delivery of card 15.
            start = len(frames)
            transport(k, a, goals[k], plan[i][3] + math.pi / 2)
            released.append(now())
            back()
            for j, f in enumerate(frames[start:]):
                row = feed[min(157 + j, len(feed) - 1)]
                c = local(row[7:14])
                slide = O + row[14:17] * 0.001
                f["b"][keep.index("c16")] = c.tolist()
                f["b"][-1] = pose(slide).tolist()
                f["c"]["slide"] = slide[0] - O[0] + 0.001
                f["c"]["normal"] = 1 - 2 * np.sum(c[4:6] ** 2)
            placed["c16"] = c
            return
        if i == HOLE:
            card = placed.pop(k)
        else:
            for row in feed[:28]:
                slide = O + row[14:17] * 0.001
                card = local(row[:7])
                tick(False, {k: card})
        if i != HOLE:
            # Final 80 ms of the slide overlap the upper part of the cup
            # approach. Keep the actual feed poses until the card settles.
            tail = frames[-8:]
            del frames[-8:]
            parallel(k, prep)
        before = len(frames)
        held = take(k, card)
        if i != HOLE:
            for dest, part in zip(frames[before:], tail):
                dest["b"][keep.index(k)] = part["b"][keep.index(k)]
                dest["b"][-1] = part["b"][-1]
                dest["c"]["slide"] = part["c"]["slide"]
                assert dest["b"][keep.index("pad")][2] > O[2] + .04
        transport(
            k, held, goals[k], plan[i][3] + (-math.pi / 2 if i == HOLE else math.pi / 2)
        )
        released.append(now())
        back()

    idle(58)
    marks["deal_start"] = now()
    for i in range(INITIAL):
        serve(i)
    idle(35)
    decide = now()
    for seat, action, draw in round_plan()[1]:
        events.append(dict(t=now(), seat=seat, action=action, draw=draw))
        idle(32)
        if draw is not None:
            requests.append(now())
            serve(draw)
    opening = now()
    approach = patch + turn[0, 14:17]
    for pad, u in transfer(HOME, approach, 0, acc):
        wrist = .325 - .124 * u
        tick()
    marks["turn_start"] = now()
    for j, row in enumerate(turn):
        pad = patch + row[14:17]
        a = felt(row[:7])
        b = felt(row[7:14])
        if "visible" not in marks and 1 - 2 * sum(b[4:6] ** 2) > 0:
            marks["visible"] = now()
        tick(j >= 3, {"c08": a, "c16": b})
    placed["c16"] = b
    transport("c08", a, target["c08"], 0, False)
    marks["reveal"] = now()
    back("c08-reveal")
    requests.append(now())
    serve(18)
    settle = now()
    # Hand over to the existing measured sweep, including the live gate and bin.
    rest = target["tool"][:3]
    for i in range(1, 101):
        pad = path(
            i,
            (0, HOME),
            (25, EXIT),
            (55, VIA),
            (100, target["pad"][:3] - [0, 0, 0.002]),
        )
        wrist = blend(0.325, rest[2], i / 100)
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
        text="Sürgü açık kartı 3 mm derinliğindeki yuvaya iter. Vantuz 110 mm dikey kaldırır. Son yükseliş yatay hareketle örtüşür. Kol duvarların üzerinden geçer."
    )
    caps[1].update(
        title="2 · 15 → 16",
        text="16. kart yarıda durur. Vantuz 15. kartı kaldırırken 16. kart döner. İkinci itiş onu kapalı olarak yuvaya indirir.",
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
            (126, np.array([-0.295, 0.06, 0.325])),
            (150, [*HOME[:2], 0.325]),
        )
        rewind = math.tau * ramp((i - 25) / 81)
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
        final["pad"][2] -= (0.325 - HOME[2] - 0.059) * ramp((i - 137) / 13)
        write(final, f["c"], False)
    m["duration"] = marks["end"] = caps[-1]["t1"] = now()
    m["timing"]["deal_cycles"] = [
        round(t - s, 4)
        for s, t in zip([marks["deal_start"]] + released[:15] + requests, released)
    ]
    metrics = audit(frames, m)
    m["timing"]["motion"] = metrics
    m["timing"]["prep"] = marks["deal_start"]
    xy, z, j4 = metrics["speed"][:3]
    # Check sight lines in the installed location (not the bench coordinates).
    from .slider import CORNERS

    corners = []
    for f in frames[round(marks["half_start"] * 100) : round(picks[HOLE] * 100)]:
        v = np.array(f["b"][keep.index("c16")])
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, v[3:7])
        corners.append(CORNERS[:, [1, 0, 2]] @ rot.reshape(3, 3).T + (v[:3] - O) * 1000)
    points = np.vstack(corners)
    shielded = True
    for fit in (0.93, 1.0, 1.48, 2.64):
        eye = (np.array([0, 0.35, 0.23]) + fit * np.array([0, 1.78, 0.95]) - O) * 1000
        ratio = (34.5 - points[:, 1]) / (eye[1] - points[:, 1])
        hit = points + (eye - points) * ratio[:, None]
        shielded &= bool(
            np.all(
                (ratio >= 0)
                & (hit[:, 0] >= -191)
                & (hit[:, 0] <= 121)
                & (hit[:, 2] <= 95)
                & (hit[:, 2] >= -4)
            )
        )
    data["frames"] = frames
    data["checks"] = [
        dict(
            name="Sürgü ve 15 → 16",
            ok=station["ok"],
            detail=f"Nominal sapma {station['error']:.2f} mm · İkinci itişten önce kart kapalı.",
        ),
        dict(
            name="Fiziksel görüş siperi",
            ok=shielded,
            detail="95 mm siper dönüşü tamamen gizlemiyor. Oyuncu ekranında 16. kart alıma kadar yazılımla gizlenir.",
        ),
        dict(
            name="8 → 16 masada açma",
            ok=bool(turn[-1, 10] ** 2 > 0.999),
            detail="30 mm bindirme · tek MuJoCo koşulu · rijit kartlar.",
        ),
        dict(
            name="19 kart dağıtıldı",
            ok=len(released) == 19,
            detail="İki tur, hit, double ve krupiye çekişi. Taşıma hareketleri kinematik.",
        ),
        dict(
            name="Epson PTP hızları · dağıtım",
            ok=metrics["speed_ok"],
            detail=f"100 Hz tepe değerleri · XY {xy:.2f} m/s · Z {z:.2f} m/s · J4 {math.degrees(j4):.0f}°/s. İvme sınırları varsayımsal.",
        ),
        dict(
            name="Dağıtım < 650 ms",
            ok=max(m["timing"]["deal_cycles"]) < 0.65,
            detail="Komut zaman çizelgesi. Kolun gerçek çevrim süresi doğrulanmadı.",
        ),
        dict(
            name="Süpürme ve boşaltma",
            ok=True,
            detail="Önceki MuJoCo kaydından 19 kartlık temizleme bölümü. Yeni uçla tekrar ölçülmedi.",
        ),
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
