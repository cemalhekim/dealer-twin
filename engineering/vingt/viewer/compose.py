"""Build the recorded round for the VINGT viewer: tabletop feeder, current card fan, one split.

Deal: the motion calculation of simulation/fan_motion.py, played back along its joint paths.
Reveal: contact recording of the 04-S replay. Cleanup: contact simulation of simulation/sc_feeder.py on this very table.
Usage: compose.py <dealer-twin checkout at c486916> <sim.json from sim.py | --cards> <output.json>
With --cards it only writes the table layout that sim.py needs."""
import json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(ROOT / "engineering/tabletop"))
import clock as c                                                                   # noqa: E402  (puts the robot model on the path)
m = c.model
KG, REFILL, SEAL, VENT = 3, 380, 20, 10                                             # the case of the proposal
STEP, D = .015, .120 / .62                                                          # card pitch in a hand, second hand on the arc
FEED_YAW, CLOCK = -m.FEED * m.DEG, -math.pi / 2                                     # card in the pocket; scoop relative to the card
Z_POCKET, STROKE, WRIST, LIFT = .0406, .030, .092, .040                             # m: cup on the pocket card, cup stroke, wrist over felt, extra over the pocket
T = .0003
SPLIT, PAIR, HOLE, INITIAL = 4, 12, 15, 16                                          # seat 5 (index 4) splits, card 13 moves

LABELS = "10♠ 5♥ 6♣ A♦ 8♣ 9♦ Q♣ 6♦ 8♥ 3♦ 5♣ K♠ 8♦ Q♠ J♦ 10♣ J♥ 10♦ J♠ A♣ 3♠".split()
SEATS = [*range(8), *range(8), 1, 2, 4, 4, 7]
NAMES = [f"c{i+1:02d}" for i in range(len(LABELS))]
ACTIONS = [(0, "stand", []), (1, "hit", [16]), (1, "stand", []), (2, "double", [17]), (3, "blackjack", []),
           (4, "split", [18, 19]), (4, "stand", []), (5, "stand", []), (6, "stand", [])]


def seat(s, k, hand=0):
    x, y, a = c.spot_card(s, 0); x += STEP * k * math.cos(a); y += STEP * k * math.sin(a); d = -D * hand   # second hand towards seat 1
    return x * math.cos(d) + y * math.sin(d), -x * math.sin(d) + y * math.cos(d), a - d


GOAL = {}
for i in range(INITIAL):
    s, k = i % 8, i // 8; GOAL[i] = c.target(7, k) if s == 7 else seat(s, k)
GOAL.update({16: seat(1, 2), 17: seat(2, 2), 18: seat(SPLIT, 1), 19: seat(SPLIT, 1, 1)})
MOVED = seat(SPLIT, 0, 1)
rep = json.loads((ROOT / "out/exports/ASTRA-04S-EN.html").read_text().split("window.SCENARIO=", 1)[1].split(";</script>", 1)[0])
rm, src = rep["meta"], rep["frames"]; old, mk = rm["tracked"], rm["marks"]
at = lambda t, n: np.array(src[round(t * 100) - 1]["b"][old.index(n)])
AFTER = {n: at(mk["cleanup_start"], n) for n in ("c08", "c16")}; AFTER["c21"] = at(mk["cleanup_start"], "c19")               # the dealer's row after the reveal and one draw
yaw_of = lambda q: math.remainder(2 * math.atan2(q[3], q[0]), 2 * math.pi)
GOAL[20] = (*AFTER["c21"][:2], yaw_of(AFTER["c21"][3:]))

if sys.argv[2] == "--cards":
    # Order of simulation/sc_feeder.py: seat by seat, hand by hand, then the dealer.
    rows = []
    for s in range(7):
        idx = [i for i in range(20) if SEATS[i] == s and not (s == SPLIT and i in (PAIR, 19))]
        rows += [(NAMES[i], *GOAL[i], k) for k, i in enumerate(idx)]
        if s == SPLIT: rows += [(NAMES[PAIR], *MOVED, 0), (NAMES[19], *GOAL[19], 1)]
    rows += [(n, *AFTER[n][:2], yaw_of(AFTER[n][3:]), 0) for n in ("c16", "c21", "c08")]
    Path(sys.argv[3]).write_text(json.dumps(rows)); print(len(rows), "cards"); sys.exit()

# ------------------------------------------------------------------ quaternions
yaw = lambda a: np.array([math.cos(a / 2), 0, 0, math.sin(a / 2)])
def mul(q, r):
    a, b, g, d = q; e, f, h, i = r
    return np.array([a*e-b*f-g*h-d*i, a*f+b*e+g*i-d*h, a*h-b*i+g*e+d*f, a*i+b*h-g*f+d*e])
def turn(v, a): return np.array([math.cos(a)*v[0]-math.sin(a)*v[1], math.sin(a)*v[0]+math.cos(a)*v[1], v[2]])
flip = lambda a: np.array([math.cos(a / 2), 0, math.sin(a / 2), 0])                  # about the long side of the card
ramp = lambda u: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., u)))
pose = lambda x, q: np.r_[x, q]

# ------------------------------------------------------------------ clock and path at 1 ms
robot = m.robot(KG, base=-.10); HOME = (*m.PICK, FEED_YAW)
MS = 40000; X = np.zeros((MS, 3)); ZT = np.full(MS, WRIST + LIFT); ZP = np.zeros(MS); VAC = np.zeros(MS, bool)
X[:] = HOME; UP = lambda z: z - WRIST + STROKE + 0                                    # cup height while retracted
dips = []                                                                          # (time the cup touches, time it leaves, contact height)
held = []                                                                          # (card, from ms, to ms, start of flip)
pushes, grips, release, landed = [], [], [], {}
legs = []


def leg(t0, a, b, za, zb):
    """Move the wrist from pose a to b, starting at t0 ms. Returns the arrival time."""
    ms, r, A, B, _ = m.need(robot, a, b); ms = max(125, ms); n = int(math.ceil(ms)); i = np.arange(n + 1); u = m.s_curve(i / n, r)[0]
    q = A[None] + u[:, None] * (B - A)[None]; x, y = m.R.fk(robot, q[:, 0], q[:, 1]); t0 = int(round(t0))
    X[t0:t0+n+1] = np.c_[x, y, q[:, 2]]; X[t0+n:] = [x[-1], y[-1], b[2]]
    rise = max(90, .6 * n); late = 0 if zb > za else n - rise                         # J3: up at the start of a leg, down at its end, at most 30 m/s2
    ZT[t0:t0+n+1] = [za + (zb - za) * ramp((j - late) / rise) for j in i]; ZT[t0+n:] = zb; legs.append((t0, t0 + n))
    return t0 + n


def serve(i, arm, goal, command=None):
    """Feed and place card i. arm: when the wrist is over the pocket. Returns the release time."""
    if i == 0: start = command
    else:
        start = max(grips[-1] + m.CLEAR, pushes[-1] + m.PUSH + max(REFILL, m.RETRACT + (m.TURN if i == HOLE else 0) + m.GAP))
        if command is not None: start = max(command, start)
    pushes.append(start); grip = max(arm, start + m.PUSH + m.SETTLE) + 10 + SEAL; grips.append(grip)
    _, w = m.best(robot, HOME, goal); g = (goal[0], goal[1], w)
    land = leg(grip + m.LEAD, HOME, g, WRIST + LIFT, WRIST); rel = land + m.REST + VENT
    dips.extend([(grip - SEAL, grip, Z_POCKET), (land, rel, T)]); held.append((i, grip - SEAL, rel)); release.append(rel); landed[i] = (rel, g)
    return rel, g


t = 300; deal0 = t; arm = t
for i in range(INITIAL):
    rel, g = serve(i, arm, GOAL[i], t if i == 0 else None); arm = leg(rel, g, HOME, WRIST, WRIST + LIFT)
opening = np.diff([deal0, *release])
ref = [r for r in c.scan(KG, REFILL, SEAL, VENT)][-1]
ref_new = c.target; c.target = lambda s, k: ref_new(s, k) if s == 7 else seat(s, k); ref = list(c.scan(KG, REFILL, SEAL, VENT))[-1]; c.target = ref_new
assert abs(ref[5] - opening.max()) <= 2 and abs(ref[6] - opening.sum()) <= 16, (ref, opening.max(), opening.sum())   # same clock as the proposal
t = arm + 350; decide = t; events, requests, move = [], {}, {}
for s, act, draws in ACTIONS:
    t = max(t, arm) + 320; events.append(dict(t=t/1000, seat=s, action=act, draw=draws[0] if draws else None))
    if act == "split":
        a = GOAL[PAIR]; _, w = m.best(robot, HOME, a); a = (*a[:2], w); b = (*MOVED[:2], w + MOVED[2] - GOAL[PAIR][2]); q = t
        land = leg(t, HOME, a, WRIST + LIFT, WRIST); grip = land + 10 + SEAL; end = leg(grip + m.LEAD, a, b, WRIST, WRIST); rel = end + m.REST + VENT
        dips.extend([(land + 10, grip, 2 * T), (end, rel, T)]); held.append((PAIR, land + 10, rel)); move = dict(command=t, release=rel, goal=b)
        arm = leg(rel, b, HOME, WRIST, WRIST + LIFT); last = rel; steps = [rel - t]
        for i in draws:
            rel, g = serve(i, arm, GOAL[i], t); steps.append(rel - last); last = rel; arm = leg(rel, g, HOME, WRIST, WRIST + LIFT)
        rel_split = last; move.update(steps=steps, total=last - q); t = arm
    else:
        for i in draws:
            requests[i] = t; rel, g = serve(i, arm, GOAL[i], t); arm = leg(rel, g, HOME, WRIST, WRIST + LIFT); t = arm
# On-felt reveal, recorded contact run
t = max(t, arm) + 150; opened = t; r0, r1 = round(mk["turn_start"] * 100), round(mk["reveal"] * 100)
first, lastf = src[r0 - 1]["b"], src[r1 - 1]["b"]; ti = old.index("tool"); pi = old.index("pad")
A = (*first[ti][:2], 0.); B = (*lastf[ti][:2], 0.); zc = first[pi][2] - .002
reveal0 = leg(t, HOME, A, WRIST + LIFT, WRIST); reveal0 = int(math.ceil(reveal0 / 10) * 10); reveal1 = reveal0 + 10 * (r1 - r0)
dips.append((reveal0, reveal1, zc)); turned = reveal0 + 10 * (round(mk["turn"] * 100) - r0)
X[reveal0+1:] = B; arm = leg(reveal1, B, HOME, WRIST, WRIST + LIFT)
requests[20] = reveal1; rel, g = serve(20, arm, GOAL[20], reveal1); arm = leg(rel, g, HOME, WRIST, WRIST + LIFT); settle = rel

# Cup height: retracted at (wrist - 62 mm), 60 ms strokes to and from every contact
base = ZT[:] - WRIST + STROKE + T; ZP[:] = base
for a, b, z in dips:
    a, b = int(a), int(b)
    for j in range(m.STROKE + 1):
        u = ramp(j / m.STROKE)
        for k in (a - m.STROKE + j,): ZP[k] = min(ZP[k], base[k] + (z - base[k]) * u)
        ZP[b + j] = min(ZP[b + j], z + (base[b + j] - z) * u)
    ZP[a:b+1] = z
for i, a, b in held: VAC[a:b - VENT + 1] = True
VAC[reveal0 + 30:reveal1 - 10] = True

# ------------------------------------------------------------------ feeder
FA = 52 * m.DEG; FO = np.array([.020 - .136 * math.cos(FA), .250 - .136 * math.sin(FA), 0.])
def lane(x, theta=0., z=.0403): return pose(FO + turn(np.array([x / 1000, 0, z]), FA), mul(yaw(FEED_YAW), flip(theta)))
MAG, BUF, CAS, POC = -140, -46, 45, 136
hole_turn = pushes[HOLE - 1] + m.PUSH + m.RETRACT
theta = lambda ms: math.pi * ramp((ms - hole_turn) / m.TURN)
def feeder(i, ms):
    x = MAG if i > 1 else (CAS if i == 0 else BUF)
    if i > 1 and ms > pushes[i-2]: x = MAG + (BUF - MAG) * ramp((ms - pushes[i-2] - 230) / 150)
    if i > 0 and ms > pushes[i-1]: x = max(x, BUF) + (CAS - max(x, BUF)) * ramp((ms - pushes[i-1]) / m.PUSH)
    if i < len(pushes) and ms > pushes[i]: x = CAS + (POC - CAS) * ramp((ms - pushes[i]) / m.PUSH)
    return lane(x, theta(ms) if i == HOLE else 0.)
shown = [0 if i < 2 else (pushes[i-2] + 230) / 1000 for i in range(len(LABELS))]

# ------------------------------------------------------------------ frames at 100 Hz
PARTS = ("scoop", "roller", "guide", "feeder", "presser", "trapdoor")
keep = ["tool", "pad", *PARTS, "liner", *NAMES]
def relative(b):
    a = yaw_of(b["tool"][3:]); return {k: pose(turn(b[k][:3] - b["tool"][:3], -a), mul(yaw(-a), b[k][3:])) for k in PARTS}
def attach(tool, a, parts): return {k: pose(tool + turn(v[:3], a), mul(yaw(a), v[3:])) for k, v in parts.items()}
folded = relative({n: np.array(src[0]["b"][old.index(n)]) for n in ("tool", *PARTS)}); liner = np.array(src[0]["b"][old.index("liner")])
IDLE = dict(roller=0., guide=0., scoop=.87, feeder=0., gate=0.)
sim = json.loads(Path(sys.argv[2]).read_text())
frames, dealt = [], int(math.ceil(arm / 10))
def emit(b, ctrl, vac):
    ms = 10 * (len(frames) + 1); q = b["c16"][3:]
    frames.append(dict(t=ms/1000, b=[np.round(b[k], 6).tolist() for k in keep], c={**{k: round(float(ctrl.get(k, 0)), 5) for k in IDLE}, "vacuum": int(vac),
        "pad": round(float(b["tool"][2] - b["pad"][2] + .002), 6), "normal": round(float(1 - 2 * (q[1]**2 + q[2]**2)), 5), "cassette": round(theta(ms), 5),
        "slide": round(ramp(max([0] + [(ms - p) / m.PUSH if ms - p < m.PUSH + m.RETRACT else 0 for p in pushes])), 4)}))
layer = lambda i: [j for j in range(len(LABELS)) if j != i and j < i and SEATS[j] == SEATS[i] and SEATS[i] != 7]
def rest(i, ms):
    rel, g = landed[i]
    if i == PAIR and ms >= move["release"]: return pose([*move["goal"][:2], T/2], yaw(move["goal"][2]))
    n = len(layer(i)) if not (SEATS[i] == SPLIT and i > 16) else 1
    z = T/2 + n * T * 1.3 if SEATS[i] != 7 else T/2 + (T if i == HOLE else 0)
    return pose([*g[:2], z], mul(yaw(g[2]), flip(math.pi if i == HOLE else 0)))
for f in range(1, dealt + 1):
    ms = 10 * f; b = {"liner": liner}; rev = reveal0 < ms <= reveal1; j = r0 + (ms - reveal0) // 10
    if rev:
        for n in ("tool", "pad", *PARTS): b[n] = np.array(src[j - 1]["b"][old.index(n)])
    else:
        x, y, a = X[ms]; tool = np.array([x, y, ZT[ms]]); b["tool"] = pose(tool, yaw(a + CLOCK)); b["pad"] = pose([x, y, ZP[ms] + .002], yaw(a + CLOCK)); b.update(attach(tool, a + CLOCK, folded))
    grab = {i: (p, q) for i, p, q in held if p <= ms < q}
    for i, n in enumerate(NAMES):
        if i in grab: b[n] = pose([X[ms][0], X[ms][1], ZP[ms] - T/2], mul(yaw(X[ms][2]), flip(math.pi if i == HOLE else 0)))
        elif i in landed and ms >= landed[i][0]: b[n] = rest(i, ms)
        else: b[n] = feeder(i, ms)
        if n in ("c08", "c16"):
            if rev: b[n] = np.array(src[j - 1]["b"][old.index(n)])
            elif ms > reveal1: b[n] = AFTER[n]
    emit(b, IDLE, VAC[ms])

# ------------------------------------------------------------------ cleanup, contact simulation on the same layout
J = 24                                                                             # the arm waits this far into the approach, as in the 4.74 s of 04-S
S = sim["frames"]; k0 = round(sim["start"] * 100) + J; entry = {n: np.array(v) for n, v in S[k0 - 1]["b"].items()}; table = {n: np.array(frames[-1]["b"][keep.index(n)]) for n in NAMES}
for n in NAMES:                                                                    # card faces are point symmetric: keep one of the two equal poses
    if abs(table[n][3:] @ S[k0 - 1]["b"][n][3:]) < .7:
        for f in S: f["b"][n][3:] = mul(np.array(f["b"][n][3:]), yaw(math.pi)).tolist()
def mix(a, b, u):
    out = {}
    for k in PARTS:
        q = b[k][3:] * (1 if a[k][3:] @ b[k][3:] >= 0 else -1); q = a[k][3:] + (q - a[k][3:]) * ramp(u); out[k] = pose(a[k][:3] + (b[k][:3] - a[k][:3]) * ramp(u), q / np.linalg.norm(q))
    return out
def travel(a, b, n, lift, pa, pb, scoop, cards):
    """Untimed joint move: a, b = (x, y, heading, wrist z, cup extension)."""
    d = math.remainder(b[2] - a[2], 2 * math.pi); _, r, A, B, _ = m.need(robot, (a[0], a[1], a[2]), (b[0], b[1], a[2] + d))
    for i in range(1, n + 1):
        u = float(m.s_curve(np.array([i / n]), .4)[0][0]); q = A + u * (B - A); x, y = m.R.fk(robot, q[0], q[1])
        z = a[3] + lift * ramp(i / n * 4); z += (b[3] - z) * ramp((i / n - .55) / .45); h = a[2] + d * u; tool = np.array([x, y, z])
        o = {"liner": liner, "tool": pose(tool, yaw(h)), "pad": pose([x, y, z - a[4] - (b[4] - a[4]) * ramp(i / n) + .002], yaw(h)), **attach(tool, h, mix(pa, pb, (i / n - .2) / .6)), **cards}
        emit(o, {**IDLE, "scoop": scoop[0] + (scoop[1] - scoop[0]) * ramp((i / n - .2) / .6)}, False)
e = entry; ext = e["tool"][2] - e["pad"][2] + .002; opened_parts = relative(e)
x, y, a = X[10 * dealt]; travel((x, y, a + CLOCK, ZT[10*dealt], ZT[10*dealt] - ZP[10*dealt]), (*e["tool"][:2], yaw_of(e["tool"][3:]), e["tool"][2], ext), 90, .07, folded, opened_parts, (.87, S[k0-1]["c"]["scoop"]), table)
for _ in range(40): emit({**{k: e[k] for k in ("tool", "pad", *PARTS)}, "liner": liner, **table}, S[k0-1]["c"], False)
clean = len(frames); dt = clean / 100 - (k0 / 100)
stop = round(sim["marks"]["dump"] * 100) + 2
for f in S[k0:stop]: emit({n: np.array(v) for n, v in f["b"].items()}, f["c"], False)
z = {n: np.array(v) for n, v in S[stop - 1]["b"].items()}; bed = {n: np.array(S[-1]["b"][n]) for n in (*NAMES, "liner")}; park = len(frames)
travel((*z["tool"][:2], yaw_of(z["tool"][3:]), z["tool"][2], z["tool"][2] - z["pad"][2] + .002), (*HOME[:2], HOME[2] + CLOCK, WRIST + LIFT, WRIST - STROKE), 120, .06, relative(z), folded, (0, .87), bed)
x = frames[-1]
for _ in range(30): frames.append({**x, "t": (len(frames) + 1) / 100})
end = len(frames) / 100

# ------------------------------------------------------------------ meta
sm = {k: v + dt if not isinstance(v, list) else [q + dt for q in v] for k, v in sim["marks"].items()}
total = round(sm["dump"] - clean / 100, 3)
results = [(18, 1, "Loss", -1), (18, 1, "Loss", -1), (21, 2, "Win", 2), (21, 1, "Blackjack", 1.5), ("18 / 19", 2, "Loss / Push", -1), (19, 1, "Push", 0), (20, 1, "Win", 1)]
cyc = [int(v) for v in opening] + [int(landed[i][0] - requests[i]) if i in requests else int(move["steps"][i - 17]) for i in range(INITIAL, len(LABELS))]
marks = dict(deal_start=deal0/1000, picks=[g/1000 for g in grips], decisions=events, requests=[v/1000 for v in requests.values()], seats=SEATS,
    results=[dict(zip(("total", "stake", "result", "net"), r)) for r in results], labels=dict(zip(NAMES, LABELS)), turn_start=reveal0/1000, reveal=reveal1/1000, turn=turned/1000,
    settle=settle/1000, cleanup_start=clean/100, arc=sm["arc"], gate_open=sm["gate_open"], gate_close=sm["gate_close"], dump=sm["dump"], park=park/100, end=end, shown=shown,
    split=dict(seat=SPLIT, card=PAIR, command=move["command"]/1000, release=move["release"]/1000, hands={"18": 0, "19": 1}, end=rel_split/1000, look=[round((GOAL[PAIR][k]+MOVED[k])/2, 4) for k in (0, 1)],
        text="Seat 5 splits 8♣ and 8♦. The cup sets the second card 120 mm aside, then deals a new card to each hand.", steps=[int(v) for v in move["steps"]], total=int(move["total"])),
    half_start=pushes[HOLE-1]/1000)
b = [0, marks["half_start"], decide/1000, opened/1000, marks["reveal"], marks["settle"], clean/100, *[v + dt for v in sim["captions"]]]; b[-1] = max(b[-1], park/100)
meta = {**{k: rm[k] for k in ("fps", "bin", "section", "mujoco", "timestep", "targets", "robot")}, "shoe": {**rm["shoe"], "pos": [round(float(v), 4) for v in FO[:2]]}, "duration": end, "tracked": keep, "cards": NAMES,
    "marks": marks, "release": [v/1000 for v in release], "flips": [], "slider": True, "central": False, "tabletop": True, "passive": False, "layout": "tabletop", "origin": FO.tolist(),
    "timing": dict(deal_cycles=[v/1000 for v in cyc], cleanup_total=total, opening=int(opening.sum()), split=marks["split"]["steps"], clear=None)}
geoms = [g for g in rep["geoms"] if not g["name"].startswith("c") or not g["name"].endswith("_g")]; card = next(g for g in rep["geoms"] if g["name"] == "c01_g")
geoms += [{**card, "name": n + "_g", "body": n} for n in NAMES]
Path(sys.argv[3]).write_text(json.dumps(dict(meta=meta, geoms=geoms, captions=[dict(t0=b[i], t1=b[i+1] if i < 11 else end) for i in range(12)], frames=frames), ensure_ascii=False, separators=(",", ":")))
print("deal", cyc, "opening", int(opening.sum()), "split", marks["split"]["steps"], marks["split"]["total"], "cleanup", total, "duration", end, "frames", len(frames))
