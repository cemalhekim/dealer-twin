"""One full round of the combined cell for the viewer, 200 frames per second.
Dealing, feeder and stacking are motion plans. Reveal, clearing and the fall into the tray come from the MuJoCo recording (sweep.py round)."""
import json, math, base64, sys, importlib.util
from pathlib import Path
import numpy as np
import cell as C
from cell import R, DEG
from orbit.round import SHOE
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT/"out/birlesik"; FPS = 200; dt = 5
ZP, RING_UP, CUP = .036, .080, .030           # lane level above the felt, raised ring above the tip plane, cup stroke
PITCH, HALF = .091, .027
raw = lambda s, t: np.frombuffer(base64.b64decode(s), t); b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
q5 = lambda x: (lambda u: u**3*(10-15*u+6*u*u))(np.clip(x, 0, 1))
spec = importlib.util.spec_from_file_location("h03plan", ROOT/"engineering/h03/plan.py"); H3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(H3)

def qmul(a, b): w, x, y, z = a; W, X, Y, Z = b; return np.array([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W])
def cardpose(x, y, z, th, roll, sg):
    """q of the first card segment. th: long axis, clockwise from +y. roll about the long axis (pi = face down). sg = -1: half turn."""
    q = qmul([math.cos(th/2), 0, 0, -math.sin(th/2)], [math.cos(roll/2), 0, math.sin(roll/2), 0])
    if sg < 0: q = qmul(q, [0, 0, 0, 1.])
    w, i, j, k = q; ex = np.array([1-2*(j*j+k*k), 2*(i*j+w*k), 2*(i*k-w*j)]); return np.r_[np.array([x, y, z]) - ex*HALF, q, np.zeros(6)], ex

class Rec:
    def __init__(s, r):
        s.r = r; s.arm = raw(r["arm"], "<f4").reshape(-1, r["armw"]); s.n = r["n"]; s.c = [(raw(c["f"], "<u2"), raw(c["q"], "<i2").reshape(-1, 13)) for c in r["cards"]]
    def card(s, i, f): F, Q = s.c[i]; return Q[max(0, np.searchsorted(F, f, "right")-1)]
    def unpack(s, v): return np.r_[v[:3]/20000, v[3:7]/32000, v[7:]/10000]

def r0_sweep(src, tc):
    x, y = R.fk(C.robot(), src.arm[:, 0], src.arm[:, 1]); f = int(round(tc*FPS)) + 5; d = np.hypot(np.gradient(x), np.gradient(y)); lim = f + int(np.nonzero(d[f:] < 2e-5)[0][0]); return (lim+2)/FPS

def main():
    src = Rec(json.load(open(OUT/"rec_round.json"))); r0 = src.r; p = C.robot(); fr = lambda t: int(round(t*FPS))
    lays0 = r0["lays"]; tc, tr = r0["t_clear"], r0["t_reveal"]; fc = fr(tc); ts = r0_sweep(src, tc); fs = fr(ts)       # fs: ring on the felt at seat 1, sweep not started
    LOW = 120                                             # ms, the ring comes down 35 mm after the command
    # ---- clock, ms
    T0 = 500; seq = [(l["seat"], l["k"]) for l in lays0]; steps = []; phases = [(T0/1e3, "deal", "Dağıtım")]
    for q in C.deal(p, seq[:16]): steps.append({k: (v + T0 if k in ("start", "ready", "touch", "sealed", "go", "land", "release", "back") else v) for k, v in q.items()})
    now = steps[-1]["back"]; reveal = None
    for i in range(16, 19):
        now += 700
        if i == 18: reveal = now; phases.append((now/1e3, "reveal", "Kapalı kart açılır")); now += 550; phases.append((now/1e3, "draw", "Krupiye kart çeker"))
        else: phases.append((now/1e3, "hit", f"{seq[i][0]+1}. oyuncu: " + ("Kart ister" if i == 16 else "İkiye katlar")))
        q = C.deal(p, [seq[i]])[0]; s = {k: (v + now if k in ("start", "ready", "touch", "sealed", "go", "land", "release", "back") else v) for k, v in q.items()}; s["req"] = now; steps.append(s); now = s["back"]
    # ---- to the start of the sweep, wait for the payout with the ring lowered to 35 mm
    a0 = src.arm[fs]; xy0 = R.fk(p, a0[0], a0[1]); pose0 = (float(xy0[0]), float(xy0[1]), -float(a0[2])); home = (*C.PICK, -C.FEED*DEG)
    Tw = max(C.leg(p, home, pose0), 300); wait_to = now + 250 + Tw + 300 + 150; clear = int(math.ceil(wait_to/5)*5); cs = clear + LOW; phases.append((clear/1e3, "clear", "Masa toplanır"))
    te = next(q[0] for q in r0["phases"] if q[1] == "empty"); f_up = fr(te + .30); phases.append((cs/1e3 + te - ts, "empty", "Kartlar tepside"))
    a1 = src.arm[f_up]; xy1 = R.fk(p, a1[0], a1[1]); pose1 = (float(xy1[0]), float(xy1[1]), -float(a1[2])); t_up = cs + (f_up-fs)*dt
    Tb = max(C.leg(p, pose1, home), 500); parked = t_up + Tb; end = max(parked, cs + (src.n-1-fs)*dt); N = end//dt + 1
    arm = np.zeros((N, 10)); t = np.arange(N)*dt                 # q1 q2 yaw z3 ring paddle feed | cup shuttle cassette
    def home_state(): q = R.ik(p, *C.PICK, C.ELB); return np.array([C.canon(float(q[0])), float(q[1]), C.FEED*DEG])
    H = home_state(); arm[:, :3] = H; arm[:, 3] = ZP; arm[:, 4] = RING_UP; arm[:, 7] = CUP
    def move(t0, T, a, b, z0, z1, tz=None):
        ms, ramp, A, B, _ = C.need(p, a, b); m = (t > t0) & (t <= t0+T); u = C.s_curve((t[m]-t0)/T, ramp)[0][:, None]
        arm[m, :3] = np.c_[A[:2] + u*(B-A)[:2], -(A[2] + u[:, 0]*(B[2]-A[2]))]; arm[m, 3] = z0 + (z1-z0)*q5((t[m]-t0)/(tz or T)) if z1 > z0 or tz is None else z0 + (z1-z0)*q5((t[m]-t0-T+tz)/tz)
        arm[t > t0+T, :3] = [*B[:2], -B[2]]; arm[t > t0+T, 3] = z1
    def cup(t0, T, a, b): m = t > t0; arm[m, 7] = a + (b-a)*q5((t[m]-t0)/T)
    final = []; cards = np.zeros((19, N, 13)); vis = np.zeros((19, N), bool); err = []
    S = [s["start"] for s in steps]; al = C.FEED*DEG; u = np.array([math.sin(al), math.cos(al)])
    sh = lambda ti: np.sum([q5((t-s)/C.PUSH) for s in ti], 0)
    turn = np.zeros(N)
    for i, s in enumerate(steps):
        cup(s["touch"]-C.STROKE, C.STROKE, CUP, 0); cup(s["sealed"], C.STROKE, 0, CUP)
        g = s["goal"]; TT = s["land"]-s["go"]; move(s["go"], TT, home, g, ZP, 0, 113); cup(s["land"]-C.STROKE, C.STROKE, CUP, 0)
        bk = s["back"]-s["release"]; move(s["release"], bk, g, home, 0, ZP, 113); cup(s["release"], C.STROKE, 0, CUP)
        arm[t > s["back"], :3] = H
        if i != 15:
            t1 = (S[i-1] if i else 0) + C.PUSH + C.RETRACT
            if i: turn += math.pi*q5((t-t1)/C.TURN)
    # ---- cards
    for i, s in enumerate(steps):
        goal = src.unpack(src.card(i, fr(tr)-1 if i == 15 else fc)); down = i == 15; nz = 1-2*(goal[4]**2+goal[5]**2); err.append(nz)
        w = goal[3:7]/np.linalg.norm(goal[3:7]); exg = np.array([1-2*(w[2]**2+w[3]**2), 2*(w[1]*w[2]+w[0]*w[3]), 2*(w[1]*w[3]-w[0]*w[2])]); cg = goal[:3] + exg*HALF
        th1 = -s["goal"][2]; _, exf = cardpose(0, 0, 0, th1, math.pi if down else 0, 1); sg = 1 if exf @ exg > 0 else -1
        pushes = [S[j] for j in range(max(0, i-2), i+1)]; known = 3 - len(pushes)                # strokes that move this card from the mouth to the pocket
        pos = -3*PITCH + known*PITCH + PITCH*sh(pushes)
        if i >= 3: pos = pos - .075*(1-q5((t-S[i-3]-C.PUSH)/200)); first = S[i-3]+C.PUSH
        else: first = -1
        t1 = (S[i-1]+C.PUSH+C.RETRACT) if i else -10**6; roll = np.full(N, math.pi) if down else math.pi*(1 + q5((t-t1)/C.TURN))
        held = (t > s["touch"]) & (t <= s["release"])
        for f in range(N):
            if t[f] < first or t[f] > s["release"]: continue
            vis[i, f] = True
            if t[f] <= s["touch"]: x, y = np.array(C.PICK) + u*pos[f]; z = ZP + .0003; cards[i, f] = cardpose(x, y, z, al, roll[f], sg)[0]
            else:
                x, y = R.fk(p, arm[f, 0], arm[f, 1]); k = q5((t[f]-s["land"]+40)/40); z = arm[f, 3] + arm[f, 7] + .0003
                v = cardpose(x, y, z, arm[f, 2], math.pi if down else 0, sg)[0]
                if k > 0: cv = cardpose(*(np.array([x, y, z])*(1-k) + cg*k), arm[f, 2], math.pi if down else 0, sg)[0]; v[:3] = cv[:3]
                cards[i, f] = v
        rel = t > s["release"]; vis[i, rel] = True
        g2 = goal.copy()
        if g2[3:7] @ cards[i, min(N-1, s["release"]//dt)][3:7] < 0: g2[3:7] *= -1
        cards[i, rel] = g2
        if down:
            for f in np.nonzero((t >= reveal) & (t < cs))[0]: cards[i, f] = src.unpack(src.card(i, min(fc, fr(tr) + int(t[f]-reveal)//dt)))
        for f in np.nonzero(t >= cs)[0]: cards[i, f] = src.unpack(src.card(i, min(src.n-1, fs + int(t[f]-cs)//dt)))
        final.append(cg)
    # ---- plate, sweep, return
    for f in np.nonzero((t >= reveal) & (t < reveal+600))[0]: arm[f, 5] = src.arm[min(src.n-1, fr(tr) + int(t[f]-reveal)//dt), 5]
    move(now+250, Tw, home, pose0, ZP, ZP); m = t > now; k = now+250+Tw                     # over the card machine: J3 up first, down only at the start of the sweep
    arm[m, 3] = ZP + (.170-ZP)*q5((t[m]-now)/250) + (float(a0[3])-.170)*q5((t[m]-k)/300); arm[m, 4] = RING_UP + (float(a0[4])+.035-RING_UP)*q5((t[m]-k)/300)
    m = (t > clear) & (t <= cs); arm[m, 4] = float(a0[4]) + .035*(1-q5((t[m]-clear)/LOW))
    for f in np.nonzero((t >= cs) & (t <= t_up))[0]: arm[f, :6] = src.arm[min(src.n-1, fs + int(t[f]-cs)//dt), :6]
    move(t_up, Tb, pose1, home, float(a1[3]), ZP); m = t > t_up; arm[m, 4] = float(a1[4]) + (RING_UP-float(a1[4]))*q5((t[m]-t_up)/200)
    arm[:, 7] = np.where(t > now, CUP, arm[:, 7])
    arm[:, 8] = sum(q5((t-s)/C.PUSH) - q5((t-s-C.PUSH)/C.RETRACT) for s in S); arm[:, 9] = turn
    arm[:, 2] = np.unwrap(arm[:, 2]); q = arm[:, :2]; v = np.gradient(q, dt/1e3, axis=0); a = np.gradient(v, dt/1e3, axis=0)
    t1, t2 = R.torque(p, q[:, 1], v[:, 0], v[:, 1], a[:, 0], a[:, 1]); L = R.limits(p); load = 100*np.maximum(abs(t1)/L[0], abs(t2)/L[1])
    x, y = R.fk(p, q[:, 0], q[:, 1]); sp = np.hypot(np.gradient(x, dt/1e3), np.gradient(y, dt/1e3))
    out = dict(n=N, fps=FPS, armw=10, arm=b64(arm.astype("<f4")), load=b64(np.clip(load, 0, 100).astype("<f4")), speed=b64(sp.astype("<f4")), cards=[])
    for i in range(19):
        Q = cards[i].copy(); Q[:, :3] *= 20000; Q[:, 3:7] *= 32000; Q[:, 7:] *= 10000; Q = np.round(Q).clip(-32767, 32767).astype("<i2"); idx = np.nonzero(vis[i])[0]; keep = [idx[0]]
        for f in idx[1:]:
            if np.abs(Q[f].astype(int)-Q[keep[-1]]).max() > 2:
                if keep[-1] != f-1: keep.append(f-1)
                keep.append(f)
        out["cards"].append(dict(id=SHOE[i], f=b64(np.array(keep, "<u2")), q=b64(Q[keep])))
    out["lays"] = [dict(i=i, seat=s["seat"], k=s["k"], up=i != 15, kind="initial" if i < 16 else "demand", req=s.get("req", 0)/1e3 or None, release=s["release"]/1e3, rest=s["release"]/1e3) for i, s in enumerate(steps)]
    rel = [T0] + [s["release"] for s in steps[:16]]; iv = np.diff(rel).tolist() + [s["release"]-s["req"] for s in steps[16:]]
    m0 = r0["metrics"]; out.update(phases=phases, t_start=T0/1e3, t_reveal=reveal/1e3, t_clear=clear/1e3, metrics=dict(times=iv, worst=max(iv), deal16=(rel[-1]-T0)/1e3, clear=m0["clear"]-(ts-tc)+LOW/1e3, left=m0["left"], ready=(parked-clear)/1e3, reveal=m0["reveal"]))
    out["plan"] = H3.plan(src.r); json.dump(out, open(OUT/"round.json", "w"), default=float); print(out["metrics"], N, "faces", np.round(err, 3).min(), np.round(err, 3).max())
    np.savez(OUT/"check.npz", arm=arm, t=t, cards=cards, vis=vis, marks=np.array([now, clear, cs, t_up, parked]), touch=[s["sealed"] for s in steps], rel=[s["release"] for s in steps])
    full = json.load(open(OUT/"rec_full.json")); A = Rec(full).arm; ext = np.zeros((len(A), 10)); ext[:, :7] = A[:, :7]; ext[:, 6] = 0; ext[:, 7] = CUP; full["arm"] = b64(ext.astype("<f4")); full["armw"] = 10; full["plan"] = H3.plan(full); json.dump(full, open(OUT/"full.json", "w"))
main()
