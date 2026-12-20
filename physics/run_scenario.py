"""One blackjack round at design speed in MuJoCo: deal, reveal, cleanup, dump, reset.

    .venv/bin/python -m physics.run_scenario            # checks + gripper3d/data/scenario.json

Pipeline (real time, no slow-motion):
  deal      16 initial cards from the spring magazine, then hit and double
  reveal    turn the hole card, draw on 16, settle on 19
  cleanup   scoop sweeps the dealer cards, the S1->S7 arc, dumps into the bin  target < 5 s
  reset     return above the stationary magazine
Timing uses script events and simulated contacts. Studio pauses are illustrative.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import mujoco
import numpy as np

from .round_plan import HOLE, INITIAL, name as card_name, rank, round_plan, total
from .scene import (BIN, CARD, E_CARRY, E_GRIP, FLIP_FEED, HOLE_CARD, N_CARDS, NAP, PAD, SHOE,
                    UP_CARD, BACK_X, SEAT_Z, SCOOP, HINGE, ROLLER, GUIDE, FEEDER, build_mjcf, lip_offset,
                    profile_points, shoe_cards, spot_card)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "gripper3d" / "data" / "scenario.json"

# nominal arm settings (SCARA class) and process speeds
DEAL_V, DEAL_A = 4.0, 45.0          # defaults for untimed moves only
CARRY_A = 10.0                      # m/s^2 speeding up with cards in the scoop (they are pushed to the back wall)
BRAKE_A = 6.0                       # m/s^2 braking: scoop tilted back 26 deg, gravity + friction hold ~5.6 m/s^2
RUN_OUT = 0.30                      # m of straight run-out after the arc, before braking
TILT = 0.45                         # rad, scoop tilted back while carrying cards
SWEEP_V = 1.2                       # m/s lip speed on the felt
ARC_R = 0.645
HANG = PAD["hang"] + PAD["t"]       # plate to pad face at zero extension
P_UP = E_GRIP                       # pad extension while travelling: card in the finger plane
TARGETS = {"deal": 0.650, "cleanup": 5.0}


# ----------------------------------------------------------------------------- geometry + timing


def yaw_quat(yaw: float) -> np.ndarray:
    return np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)])


def lip_to_tool(lip_xy, yaw, phi=0.0, z_lip=-NAP):
    """Tool pose that puts the scoop lip (hinge at `phi`) at lip_xy, height z_lip."""
    ox, oz = lip_offset(phi)
    c, s = math.cos(yaw), math.sin(yaw)
    return (lip_xy[0] - c * ox, lip_xy[1] - s * ox, z_lip - oz, yaw)


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def trapezoid(d: float, vmax: float, amax: float):
    """Rest-to-rest move of length d with cosine-blended acceleration (jerk-limited).
    Returns (duration, timing u -> fraction of d)."""
    if d < 1e-9:
        return 0.0, lambda u: 1.0
    v = vmax
    ta = math.pi * v / (2 * amax)
    if d < v * ta:                                  # no cruise phase
        v = math.sqrt(2 * d * amax / math.pi)
        ta = math.pi * v / (2 * amax)
    T = d / v + ta

    def s(t):
        if t <= ta:
            return v / 2 * (t - ta / math.pi * math.sin(math.pi * t / ta))
        if t <= T - ta:
            return v * ta / 2 + v * (t - ta)
        r = T - t
        return d - v / 2 * (r - ta / math.pi * math.sin(math.pi * r / ta))

    return T, lambda u: min(1.0, max(0.0, s(u * T) / d))


def trapezoid2(d: float, vmax: float, a_acc: float, a_dec: float):
    """Like trapezoid() with separate acceleration and deceleration limits (cruise assumed reachable).
    Returns (duration, timing, time at which deceleration starts)."""
    ta, td = math.pi * vmax / (2 * a_acc), math.pi * vmax / (2 * a_dec)
    cruise = d - vmax * (ta + td) / 2
    assert cruise > 0, "segment too short for the cruise speed"
    T = ta + cruise / vmax + td

    def s(t):
        if t <= ta:
            return vmax / 2 * (t - ta / math.pi * math.sin(math.pi * t / ta))
        if t <= T - td:
            return vmax * ta / 2 + vmax * (t - ta)
        r = T - t
        return d - vmax / 2 * (r - td / math.pi * math.sin(math.pi * r / td))

    return T, (lambda u: min(1.0, max(0.0, s(u * T) / d))), T - td


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Script:
    """Time-indexed tool path and actuator set-points."""

    def __init__(self, pose):
        self.tool = []          # (t0, t1, fn(u) -> pose, timing)
        self.ctrl = {}          # name -> [(t0, t1, v0, v1)]
        self.captions = []
        self.t = 0.0
        self.pose = pose

    def path(self, fn, dur, timing=smooth):
        if dur <= 0:
            return
        self.tool.append((self.t, self.t + dur, fn, timing))
        self.pose = fn(1.0)
        self.t += dur

    def go(self, pose, dur=None, vmax=DEAL_V, amax=DEAL_A, z="linear"):
        """Straight move. z="early": height reached in the first 60 % (arrive from above a box);
        z="late": height kept for the first 40 % (leave a box upwards first)."""
        p0 = self.pose
        pose = (*pose[:3], p0[3] + wrap(pose[3] - p0[3]))
        T, timing = trapezoid(math.dist(p0[:3], pose[:3]), vmax, amax)
        T = max(T, abs(pose[3] - p0[3]) / 6.0)      # yaw bound for untimed moves
        if dur is not None:
            T, timing = dur, smooth
        zf = {"linear": lambda u: u, "early": lambda u: smooth(u / 0.6),
              "late": lambda u: smooth((u - 0.4) / 0.6)}["early" if z == "shoe" else z]
        # Clear the magazine with the folded scoop before descending onto the stack.
        hop, start, span = (.055, .68, .32) if z == "shoe" else (.008 if z == "early" else 0., .85, .15)

        def fn(u, a=p0, b=pose):
            p = [x + (y - x) * u for x, y in zip(a, b)]
            p[2] = a[2] + (b[2] + hop - a[2]) * zf(u) - hop * smooth((u - start) / span)
            return tuple(p)

        self.path(fn, T, timing)
        return T

    def wait(self, dur):
        p = self.pose
        self.path(lambda u: p, dur, lambda u: u)

    def set(self, name, value, dur=0.0, at=None):
        t0 = self.t if at is None else at
        seq = self.ctrl.setdefault(name, [])
        v0 = seq[-1][3] if seq else 0.0
        seq.append((t0, t0 + dur, v0, value))

    def caption(self, t0, t1, title, text, step):
        self.captions.append({"t0": round(t0, 4), "t1": round(t1, 4), "title": title, "text": text, "step": step})

    def tool_at(self, t):
        for t0, t1, fn, timing in self.tool:
            if t0 <= t <= t1:
                return fn(timing((t - t0) / (t1 - t0)))
        return self.pose

    def ctrl_at(self, name, t):
        v = 0.0
        for t0, t1, v0, v1 in self.ctrl.get(name, []):
            if t >= t1:
                v = v1
            elif t >= t0:
                v = v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0) if t1 > t0 else 1.0)
                break
            else:
                break
        return v


# ----------------------------------------------------------------------------- scenario

def deal_plan():
    """(card, x, y, yaw, layer, face_up) in dealing order."""
    names = [n for n, *_ in shoe_cards()]
    plan, k = [], 0
    for rnd in range(2):
        for spot in range(7):
            x, y, yaw = spot_card(spot, rnd)
            plan.append((names[k], x, y, yaw, rnd, True))
            k += 1
        dx, dy = (UP_CARD if rnd == 0 else HOLE_CARD)
        plan.append((names[k], dx, dy, 0.0, 0, rnd == 0))
        k += 1
    seats, _, _, _ = round_plan()
    for i in range(INITIAL, len(seats)):
        seat = seats[i]
        if seat == 7:
            plan.append((names[i], 0.040, HOLE_CARD[1], 0., 0, True))
        else:
            x, y, yaw = spot_card(seat, 1)
            plan.append((names[i], x + .020*math.cos(yaw), y + .020*math.sin(yaw), yaw, 2, True))
    return plan


def plate_for_pad(face_z, ext):
    """Plate height that puts the pad face at face_z with the pad extended by ext."""
    return face_z + HANG + ext


def flip_sequence(S, t_f, to_angle):
    """Hand the held card to the fingers, turn it over, take it back: FLIP_T from t_f.
    The feed cam opens the jaw for the stroke and lets the spring close it at the end."""
    S.set("cam", 0.0025, 0.006, at=t_f)
    S.set("feed", FLIP_FEED, 0.025, at=t_f + 0.004)
    S.set("cam", 0.0, 0.006, at=t_f + 0.030)
    S.set("vacuum", 0.0, at=t_f + 0.040)
    S.set("pad", 0.0, 0.032, at=t_f + 0.041)
    S.set("flip", to_angle, 0.100, at=t_f + 0.057)
    S.set("pad", P_UP + 0.0018, 0.026, at=t_f + 0.149)                # force-limited overtravel
    S.set("vacuum", 1.0, at=t_f + 0.172)
    S.set("cam", 0.0025, 0.006, at=t_f + 0.196)                       # jaw opens before the fingers leave
    S.set("feed", 0.0, 0.020, at=t_f + 0.202)
    S.set("cam", 0.0, 0.006, at=t_f + 0.222)
    S.set("pad", P_UP, 0.010, at=t_f + 0.222)


FLIP_T = 0.232


LEAD = 0.025                                # the pad stroke starts this long before the arm arrives


PICK_GAP = 0.012                            # pad face above the card while the arm arrives (fingers clear the magazine)


def pick(S):
    S.set("pad", P_UP + PICK_GAP + 0.002, 0.020, at=S.t - LEAD)       # stroke + 2 mm overtravel (force-limited)
    S.set("vacuum", 1.0, at=S.t - LEAD + 0.015)
    S.wait(0.012)
    S.set("pad", P_UP, 0.018)
    S.wait(0.012)


def place(S, marks=None):
    S.set("pad", E_CARRY + 0.0008, LEAD, at=S.t - LEAD)
    S.wait(0.004)
    S.set("vacuum", 0.0)
    if marks is not None:
        marks["release"].append(S.t)
    S.wait(0.008)
    S.set("pad", P_UP, 0.020)
    S.wait(0.010)


def build_scenario(flip_dwell=0.,draw_time=.095,settling=0.):
    sx, sy = SHOE["pos"]
    t = CARD["t"]
    S = Script((sx, sy, SHOE["standby"], 0.0))
    S.set("scoop", 0.87)                    # folded while dealing
    S.set("pad", P_UP)
    S.wait(0.3)
    plan = deal_plan()
    exit_x = sx + .072

    pickup_z = plate_for_pad(SHOE["stack_top"] + PICK_GAP, P_UP)

    S.go((sx, sy, pickup_z, 0.0), dur=0.3)
    marks = {"release": [], "flips": [], "deal_start": S.t}

    seats, actions, dealer, results = round_plan()
    marks.update(picks=[], decisions=[], requests=[], seats=seats, results=results,
                 labels={card_name(i): rank(i) for i in range(N_CARDS)})

    def serve(k):
        _, x, y, yaw, layer, _ = plan[k]
        marks["picks"].append(S.t)
        S.set("pad", P_UP+PICK_GAP+.00065,.018,at=S.t-LEAD)
        S.set("vacuum",1.,at=S.t-.007)
        S.wait(.023)
        S.set("pad", P_UP+PICK_GAP-.00008,.008)
        S.wait(.026)
        S.go((exit_x,sy,pickup_z,0.),dur=draw_time)
        S.set("pad", P_UP,.018)
        S.go((exit_x,sy,.283,0.),dur=.068)
        if k != HOLE:
            if settling: S.wait(settling)
            flip_sequence(S, S.t, math.pi)
            marks["flips"].append((S.t,S.t+FLIP_T))
            if flip_dwell:
                S.wait(flip_dwell)
        # Explicit cycle times are kinematic commands. The 232 ms handoff
        # finishes in flight before the 25 ms placement stroke.
        S.go((x,y,plate_for_pad((layer+1)*t,E_CARRY),yaw),dur=.260,z="late")
        place(S, marks)

    def return_to_shoe():
        S.set("flip",0.,.11,at=S.t+.033)
        S.go((sx, sy, pickup_z, 0.0), dur=.155,z="shoe")

    for k in range(INITIAL):
        if k:
            return_to_shoe()
        serve(k)
    rel = marks["release"]
    t_hole = rel[HOLE-1]+.02
    S.caption(0, t_hole, "1 · İlk dağıtım",
              "Vantuz yaylı desteye basar ve üstteki kartı 72 mm kaydırır. Servo açık gidecek kartları yolda çevirir. İki tur dağıtılır.", 1)
    return_to_shoe()
    S.wait(.55)
    S.caption(t_hole, S.t, "2 · Kapalı kart",
              "Krupiyenin ikinci kartı kapalı gelir. Yalnızca sırtı görünür. Açık kart 6 olduğu için ön kontrol gerekmez.", 2)
    t0 = S.t
    for seat, action, draw in actions:
        marks["decisions"].append(dict(t=S.t, seat=seat, action=action, draw=draw))
        S.wait(.32)
        if draw is not None:
            marks["requests"].append(S.t)
            serve(draw)
            return_to_shoe()
    S.caption(t0, S.t, "3 · Oyuncu kararları",
              "Sıra S1’den S7’ye geçer. İkiye katlayan oyuncu yalnızca bir kart alır. Kapalı kart krupiyenin sırasına kadar masada kalır.", 3)
    t0 = S.t
    hx, hy = HOLE_CARD
    S.go((hx, hy, plate_for_pad(t + PICK_GAP, P_UP), 0.0), z="late")
    pick(S)
    S.go((hx, hy, 0.105, 0.0), vmax=2.0)
    t_f = S.t
    flip_sequence(S, t_f, math.pi)
    S.wait(FLIP_T)
    marks["flips"].append((t_f, S.t))
    marks["turn_start"] = t_f
    S.go((hx, hy, plate_for_pad(t, E_CARRY), 0.0))
    place(S)
    marks["reveal"] = S.t
    S.caption(t0, S.t, "4 · Kart açılır", "Oyuncu kararları tamamlandı. Krupiye kapalı kartını çevirir.", 4)
    t0 = S.t
    for i in dealer[2:]:
        marks["requests"].append(S.t)
        return_to_shoe()
        serve(i)
    S.go((sx, sy, SHOE["standby"], 0), z="early")
    S.caption(t0, S.t, "5 · Krupiye oynar",
              f"Krupiye {total(dealer[:2])} ile kart çeker. 17 ve üzerinde durur.", 5)
    marks["settle"] = S.t
    S.wait(1.25)
    S.caption(marks["settle"], S.t, "6 · El sonuçları",
              f"Krupiye {total(dealer)} ile durur. Eller karşılaştırılır. Eşitlikte bahis iade edilir.", 6)

    # ---------------------------------------------------------------- cleanup
    marks["cleanup_start"] = S.t
    build_cleanup(S, marks)
    return S, marks


def build_cleanup(S, marks):
    t_c0 = S.t
    hy = HOLE_CARD[1]
    x_start, x_end = 0.180, -0.250          # braking (~160 mm) starts after the up card
    start = lip_to_tool((x_start, hy), 0.0)
    S.set("scoop", 0.0, 0.25)
    S.set("roller", -150.0, 0.1)          # 1.65 m/s surface
    S.set("guide", -250.0, 0.1)           # 1.5 m/s
    S.set("feeder", 210, 0.1)
    S.go((start[0], start[1], start[2] + 0.02, 0.0), dur=0.25)
    S.go(start, dur=0.08)
    S.caption(t_c0, S.t, "7 · Faraş açılır", "Temizlik başlar: faraş 50°'den 0°'a iner, bıçak keçe tüyüne girer, üç silindir içeri döner.", 7)

    # middle pass through the dealer's cards; the scoop tilts back before the braking
    t1 = S.t
    d = x_start - x_end
    T, timing, t_dec = trapezoid2(d, SWEEP_V, CARRY_A, BRAKE_A)
    S.path(lambda u: lip_to_tool((x_start - d * u, hy), 0.0), T, timing)
    S.set("scoop", TILT, 0.10, at=t1 + t_dec - 0.04)
    S.caption(t1, S.t, "8 · Ortadan başla", "Faraş krupiye kartlarının altına girer. Kartlar rampadan kayar, huni onları ortalar, alt silindir her yeni kartı destenin altına sürer; kapak desteyi yerinde tutar.", 8)

    # transit to the start of the arc, high enough for the fingers to clear the magazine
    t2 = S.t
    th0, th1 = math.radians(-78), math.radians(90)      # braking starts after S7
    a_start = lip_to_tool((ARC_R * math.sin(th0), ARC_R * math.cos(th0)), math.pi - th0)
    S.go((a_start[0], a_start[1], a_start[2] + 0.06, a_start[3]), vmax=2.5, amax=CARRY_A, z="early")
    S.set("scoop", 0.0, 0.10, at=S.t - 0.10)
    S.go(a_start, dur=0.10)
    S.caption(t2, S.t, "9 · Yayın başına", "Faraş 26° geriye yatık (kartlar oturakta kalır), aparat S1'in solundaki yay başına gider ve faraşı tekrar indirir.", 9)

    # the arc S1 -> S7, then straight on along the tangent (toward -y, past the bin) at sweep speed:
    # the last pair needs ~0.3 s under the pressure plate before the scoop may brake
    t3 = S.t
    arc = ARC_R * (th1 - th0)
    total = arc + RUN_OUT
    T, timing, t_dec = trapezoid2(total, SWEEP_V, CARRY_A, BRAKE_A)

    def sweep_pose(u):
        d = total * u
        if d <= arc:
            th = th0 + d / ARC_R
            return lip_to_tool((ARC_R * math.sin(th), ARC_R * math.cos(th)), math.pi - th)
        # past th1 = 90 deg the tangent is -y; the lip rises 3 mm off the felt, nothing left to pick up
        e = d - arc
        # Ease the wrist out of the arc without a velocity step at the offset tool.
        yaw = math.pi - th1 - e / ARC_R * (1 - e / RUN_OUT) ** 2
        return lip_to_tool((ARC_R, -e), yaw, z_lip=-NAP + 0.003 * smooth(e / 0.10))

    S.path(sweep_pose, T, timing)
    S.set("scoop", TILT, 0.10, at=S.t)
    marks["arc"] = (t3, S.t)
    S.caption(t3, S.t, "10 · Süpürme S1→S7", f"{arc:.2f} m'lik yay + {RUN_OUT:.2f} m düz çıkış, {SWEEP_V:.1f} m/s ile ({T:.2f} s). Son çift fren başlamadan baskı plakasının altına oturur. Bıçak her kartın altına girer; kartlar huniden geçip oturağa hizalanır, yeni gelen kart destenin altına girer.", 10)

    # Centre the held pack over the bin with the scoop horizontal.
    t4 = S.t
    bx, by = BIN["pos"]
    over = (bx, by-HINGE[0]-BACK_X+CARD["w"]/2, .235, math.pi/2)
    S.go((S.pose[0], S.pose[1], S.pose[2] + .04, S.pose[3]), dur=.08)
    for motor in ("roller", "guide", "feeder"):
        S.set(motor, 0., .08)
    S.go(over, vmax=2.5, amax=BRAKE_A)
    S.set("scoop", 0., .18, at=S.t-.21)
    S.set("press_lift", .012, .04)
    S.wait(.055)
    marks["gate_open"] = S.t
    S.set("gate", 1.52, .064)
    S.wait(.24)
    marks["gate_close"] = S.t
    S.set("gate", 0., .086)
    S.wait(.176)
    marks["dump"] = S.t
    S.caption(t4, S.t, "11 · Alt kapak", "Faraş şeffaf kutunun üstünde durur. Yaylı baskı kalkar. Servo tabanı açar, kartlar kendi ağırlığıyla düşer ve kapak kapanır.", 11)

    # fold, then return to the same pickup point
    t5 = S.t
    S.set("roller", 0.0, 0.1)
    S.set("guide", 0.0, 0.1)
    S.set("press_lift", 0.0, 0.1)
    S.set("feeder", 0.0, 0.1)
    S.set("scoop", 0.87, 0.3)
    S.go((0.25, 0.45, 0.20, 0.0), vmax=2.0, amax=CARRY_A)
    sx, sy = SHOE["pos"]
    S.go((sx, sy, SHOE["standby"], 0.0), dur=0.5)
    S.wait(0.3)
    marks["park"] = S.t - .05
    S.caption(t5, S.t, "12 · Yeni ele hazır",
              f"Tek şeffaf haznede {SHOE['capacity']-N_CARDS} kart kaldı. Yay bir sonraki kartı üst dayamaya bastırır. Kol aynı alma noktasına döner.", 12)
    marks["end"] = S.t


# ----------------------------------------------------------------------------- simulation + checks


def quat_to_mat(q):
    m = np.zeros(9)
    mujoco.mju_quat2Mat(m, np.asarray(q, dtype=float))
    return m.reshape(3, 3)


TRACKED = ["tool", "pad", "feed", "rotor", "finger_up", "scoop", "roller", "guide", "feeder", "presser", "magazine", "follower", "trapdoor", "liner"]


def run(fps: int = 100, probe=None, t_stop=None, script=None, init_cards=None, drive=None) -> dict:
    """init_cards: {name: (x, y, z, yaw, face_up)} overrides the start pose (development of single phases)."""
    script, marks = script or build_scenario()
    xml = build_mjcf()
    model = mujoco.MjModel.from_xml_string(drive.configure(xml) if drive else xml)
    data = mujoco.MjData(model)
    for n, (x, y, z, yaw, up) in (init_cards or {}).items():
        adr = model.jnt_qposadr[model.body(n).jntadr[0]]
        q = yaw_quat(yaw)
        if not up:
            q2 = np.zeros(4)
            mujoco.mju_mulQuat(q2, q, np.array([0.0, 0.0, 1.0, 0.0]))
            q = q2
        data.qpos[adr:adr + 7] = (x, y, z, *q)
    if init_cards:
        data.qpos[model.jnt_qposadr[model.joint("tool_free").id]:][:3] = script.tool_at(0.0)[:3]
    tool_mocap = model.body("tool_target").mocapid[0]
    cards = [n for n, *_ in shoe_cards()]
    actuators = ["pad", "feed", "flip", "cam", "scoop", "roller", "guide", "feeder", "press_lift", "gate"]
    if getattr(drive,"passive",False):
        actuators.remove("cam")
    act_id = {a: model.actuator(a).id for a in actuators}
    pad_geom = model.geom("pad_g").id
    roller_geom = model.geom("roller_g").id
    guide_geom = model.geom("guide_g").id
    finger_geoms = {model.geom(n).id for n in ("finger_lo", "finger_lo_cham", "finger_up_g", "finger_cham")}
    card_geom = {model.geom(f"{n}_g").id: n for n in cards}
    held = {"card": None, "f_vac": 0.0, "f_clamp": 0.0}

    def relpose(b1, b2):
        p1, q1 = data.body(b1).xpos, data.body(b1).xquat
        p2, q2 = data.body(b2).xpos, data.body(b2).xquat
        qi = np.zeros(4)
        mujoco.mju_negQuat(qi, q1)
        rp, rq = np.zeros(3), np.zeros(4)
        mujoco.mju_rotVecQuat(rp, p2 - p1, qi)
        mujoco.mju_mulQuat(rq, qi, q2)
        return rp, rq

    def vacuum(t):
        on = script.ctrl_at("vacuum", t) > 0.5
        if drive and drive.release(on):
            on = False
        if on and held["card"] is None:
            for i in range(data.ncon):
                con = data.contact[i]
                if pad_geom in (con.geom1, con.geom2) and con.dist < 0.0005:
                    other = con.geom2 if con.geom1 == pad_geom else con.geom1
                    if other in card_geom:
                        name = card_geom[other]
                        if drive and not drive.sealed(name, t):
                            continue
                        eq = model.equality(f"vac_{name}").id
                        rp, rq = relpose("pad", name)
                        model.eq_data[eq][3:6] = rp
                        model.eq_data[eq][6:10] = rq
                        model.eq_data[eq][10] = 1.0
                        data.eq_active[eq] = 1
                        held["card"] = name
                        break
        elif not on and held["card"] is not None:
            data.eq_active[model.equality(f"vac_{held['card']}").id] = 0
            held["card"] = None

    def apply(t):
        x, y, z, yaw = script.tool_at(t)
        data.mocap_pos[tool_mocap] = (x, y, z)
        data.mocap_quat[tool_mocap] = yaw_quat(yaw)
        for a in actuators:
            data.ctrl[act_id[a]] = script.ctrl_at(a, t)
        vacuum(t)
        if drive:
            drive.control(model, data, script)

    if drive:
        drive.initialize(data)
    apply(0.0)
    mujoco.mj_forward(model, data)
    passive = getattr(drive, "passive", False)
    tracked = TRACKED + (["finger_down"] if passive else []) + cards
    frames = []
    dt = model.opt.timestep
    every = max(1, round(1.0 / fps / dt))
    t_end = marks["end"] if t_stop is None else t_stop
    max_foam, step = 0.0, 0
    pen_series, pen_pairs = [], []
    hist = {n: [] for n in cards}               # velocity history: holding force from a 4 ms average
    AV = 16
    snaps, release_snap, clear_t, entry = {}, [], None, {}
    rel_i = 0
    scoop_id = model.body("scoop").id
    hole_id = model.body(card_name(HOLE)).id
    while data.time < t_end:
        if step or not drive:
            apply(data.time)
        mujoco.mj_step(model, data)
        step += 1
        # Gate the visible value on the measured normal, not servo command time.
        if ("turn_start" in marks and "turn" not in marks and data.time >= marks["turn_start"]
                and data.xmat[hole_id, 8] > 0):
            marks["turn"] = data.time
        if probe:
            probe(model, data, script)
        step_pen, step_pair = 0.0, None
        fing = set()
        for i in range(data.ncon):
            con = data.contact[i]
            g1, g2 = con.geom1, con.geom2
            if roller_geom in (g1, g2) or guide_geom in (g1, g2):
                max_foam = max(max_foam, -con.dist)
                continue
            if g1 in finger_geoms and g2 in card_geom:
                fing.add(card_geom[g2])
            elif g2 in finger_geoms and g1 in card_geom:
                fing.add(card_geom[g1])
            if con.dist < -step_pen:
                step_pen = -con.dist
                step_pair = (g1, g2)
        pen_series.append(step_pen)
        pen_pairs.append(step_pair)
        # holding force m * |a - g| of the card held by the vacuum or by the fingers alone
        holders = {held["card"]: "f_vac"} if held["card"] else {}
        holders.update({c: "f_clamp" for c in fing if c != held["card"]})
        for n in cards:
            h = hist[n]
            if n in holders:
                h.append(data.body(n).cvel[3:].copy())
                if len(h) > AV:
                    h.pop(0)
                    a = (h[-1] - h[0]) / (AV * dt)
                    held[holders[n]] = max(held[holders[n]], CARD["mass"] * np.linalg.norm(a - model.opt.gravity))
            elif h:
                h.clear()
        # snapshots
        while rel_i < len(marks["release"]) and data.time >= marks["release"][rel_i] + 0.05:
            release_snap.append({n: (data.body(n).xpos.copy(), data.body(n).xquat.copy()) for n in cards})
            rel_i += 1
        for key in ("reveal", "dump", "park"):
            if key in marks and key not in snaps and data.time >= marks[key] + (0.05 if key == "reveal" else 0.0):
                snaps[key] = {n: (data.body(n).xpos.copy(), data.body(n).xquat.copy()) for n in cards}
                snaps[key]["_feed"] = data.joint("spring").qpos[0]
        if "cleanup_start" in marks and data.time >= marks["cleanup_start"] and step % 8 == 0:
            sp, R = data.xpos[scoop_id].copy(), data.xmat[scoop_id].reshape(3, 3).copy()
            inside = 0
            for n in cards:
                loc = R.T @ (data.body(n).xpos - sp)
                if -SCOOP["reach"] - 0.01 < loc[0] < BACK_X + 0.003 and abs(loc[1]) < SCOOP["mouth"] / 2 + 0.002 \
                        and loc[2] > -SCOOP["drop"] - 0.01 and data.body(n).xpos[2] > 0.0015:
                    inside += 1
                    entry.setdefault(n, data.time)
            if inside == len(cards) and clear_t is None:
                clear_t = data.time
            if "gate_open" in marks and data.time >= marks["gate_open"] - 0.001 and "seat" not in snaps:
                snaps["seat"] = {n: (R.T @ (data.body(n).xpos - sp), R.T @ quat_to_mat(data.body(n).xquat)) for n in cards}
        if step % every == 0:
            frames.append({
                "t": round(data.time, 4),
                "b": [[round(float(v), 5) for v in (*data.body(n).xpos, *data.body(n).xquat)] for n in tracked],
                "c": {"vacuum": 1 if held["card"] else 0, "clamp": 1 if fing else 0,
                      **{a: round(float(data.joint({"pad":"zpad"}.get(a,a)).qpos[0] if passive and a in ("feed","flip","pad") else data.ctrl[act_id[a]]), 6 if passive else 4) for a in ("roller", "guide", "scoop", "pad", "flip", "feed", "feeder", "gate")}},
            })

    pen = np.asarray(pen_series)
    win = max(1, round(0.05 / dt))
    held_pen = np.lib.stride_tricks.sliding_window_view(pen, win).min(axis=1)
    k = int(held_pen.argmax())
    pair = pen_pairs[k + int(pen[k:k + win].argmin())]
    pen_info = {"held": float(held_pen[k]), "held_pair": pair and (model.geom(pair[0]).name, model.geom(pair[1]).name),
                "held_t": k * dt, "peak": float(pen.max())}
    result = {"marks": marks, "release_snap": release_snap, "snaps": snaps, "clear_t": clear_t, "entry": entry,
              "f_vac": held["f_vac"], "f_clamp": held["f_clamp"], "pen": pen_info, "foam": max_foam}
    if t_stop is not None:
        return {"raw": result, "data": data, "model": model, "frames": frames}
    checks = evaluate(result, cards, drive.preload + drive.spring*.00015, drive.mu) if passive else evaluate(result, cards)
    return {"meta": {"fps": fps, "timestep": dt, "duration": round(t_end, 3), "mujoco": mujoco.__version__,
                     "shoe": SHOE, "bin": BIN, "tracked": tracked, "cards": cards,
                     "marks": {k: v for k, v in marks.items() if k not in ("release", "flips")},
                     "release": [round(r, 4) for r in marks["release"]], "flips": marks["flips"],
                     "timing": timing_summary(result), "targets": TARGETS, "section": scoop_section(model)},
            "geoms": export_geoms(model), "frames": frames, "captions": script.captions, "checks": checks}


def scoop_section(model) -> dict:
    """Side section of the scoop in the scoop (hinge) frame, mm, for the viewer's drawing."""
    def xz(body):
        p = model.body(body).pos
        return [round(p[0] * 1000, 2), round(p[2] * 1000, 2)]

    return {"floor": [[round(x * 1000, 2), round(z * 1000, 2)] for x, z, _ in profile_points()],
            "hinge_in_tool": [round(v * 1000, 1) for v in (HINGE[0], HINGE[2])],
            "roller": xz("roller") + [ROLLER["r"] * 1000], "guide": xz("guide") + [GUIDE["r"] * 1000],
            "feeder": xz("feeder") + [FEEDER["r"] * 1000], "presser": xz("presser"),
            "back_x": round(BACK_X * 1000, 2), "seat_z": round(SEAT_Z * 1000, 2), "card_w": CARD["w"] * 1000}


def timing_summary(r):
    m = r["marks"]
    rel = m["release"][:INITIAL]
    cyc = [rel[0] - m["deal_start"]] + [b - a for a, b in zip(rel, rel[1:])]
    cyc.extend(release-request for release, request in zip(m["release"][INITIAL:], m["requests"]))
    t0 = m["cleanup_start"]
    return {"deal_cycles": [round(c, 4) for c in cyc],
            "clear": None if r["clear_t"] is None else round(r["clear_t"] - t0, 3),
            "cleanup_total": round(m["dump"] - t0, 3)}


def evaluate(r, cards, preload=2., friction=.8) -> list[dict]:
    out = []
    plan = deal_plan()
    tm = timing_summary(r)

    def check(name, ok, detail):
        out.append({"name": name, "ok": bool(ok), "detail": detail})

    cyc = tm["deal_cycles"]
    worst = int(np.argmax(cyc))
    check("Dağıtım < 650 ms (her kart)", max(cyc) < TARGETS["deal"],
          f"en uzun {max(cyc) * 1000:.0f} ms (kart {worst + 1}), ortalama {np.mean(cyc) * 1000:.0f} ms; ilk dağıtımda çevrim, ek kartlarda komuttan bırakmaya")

    errs, flat_bad, face_bad = [], [], []
    for k, (name, x, y, yaw, layer, up) in enumerate(plan):
        pos, q = r["release_snap"][k][name]
        errs.append(math.hypot(pos[0] - x, pos[1] - y) * 1000)
        nz = quat_to_mat(q)[2, 2]
        if abs(nz) < 0.99:
            flat_bad.append(name)
        if (nz > 0) != up:
            face_bad.append(name)
    check("19 kart yerine kondu (±3 mm)", max(errs) < 3.0, f"en büyük hata {max(errs):.2f} mm")
    check("Oyuncu kartları ve açık kart yüzü yukarı, hole card yüzü aşağı",
          not flat_bad and not face_bad, "hepsi doğru ve düz" if not (flat_bad or face_bad) else f"eğik: {flat_bad}, yanlış yüz: {face_bad}")

    hole = plan[HOLE][0]
    pos, q = r["snaps"]["reveal"][hole]
    nz = quat_to_mat(q)[2, 2]
    err = math.hypot(pos[0] - HOLE_CARD[0], pos[1] - HOLE_CARD[1]) * 1000
    check("Hole card parmaklarla çevrildi: yüzü yukarı, yerinde", nz > 0.99 and err < 3.0 and "turn" in r["marks"],
          f"normal z = {nz:.3f}, konum hatası {err:.2f} mm")

    cap_vac = math.pi * PAD["r"]**2 * 0.8 * 20_000 * 0.4
    check("Vakum tutma kuvveti yeterli", r["f_vac"] < cap_vac,
          f"gereken en fazla {r['f_vac']:.3f} N; Ø25 mm vantuzda −20 kPa, %40 emniyetle {cap_vac:.1f} N")
    cap_clamp = preload * 2 * friction * 0.5
    check("Parmak sıkma kuvveti yeterli", r["f_clamp"] < cap_clamp,
          f"gereken en fazla {r['f_clamp']:.3f} N; {preload:g} N yay × 2 yüzey × μ {friction:g}, %50 emniyetle {cap_clamp:.1f} N")

    clear = tm["clear"]
    check("Masa temizliği < 5 s (19 kart faraşta)", clear is not None and clear < TARGETS["cleanup"],
          f"{clear:.2f} s" if clear is not None else f"faraşa giren {len(r['entry'])}/{len(cards)}")

    seat = r["snaps"].get("seat")
    if seat:
        loc = {n: seat[n][0] for n in cards}
        on_seat = [n for n in cards if loc[n][2] > SEAT_Z - 0.003 and loc[n][0] > BACK_X - 0.08]
        gaps = [BACK_X - (loc[n][0] + CARD["w"] / 2) for n in cards]
        ang = []
        for n in cards:
            Rc = seat[n][1]
            a = math.degrees(math.atan2(Rc[1, 0], Rc[0, 0])) % 180     # card x (short side) vs scoop depth axis
            ang.append(min(a, 180 - a))
        check("Kartlar oturakta hizalı deste oldu", len(on_seat) == len(cards) and max(gaps) < 0.008 and max(ang) < 8,
              f"oturakta {len(on_seat)}/{len(cards)}; arka duvardan en uzak kart {max(gaps) * 1000:.1f} mm; açı sapması en fazla {max(ang):.1f}°")
        # Dealer singles in sweep order, then each player's complete fan.
        groups = [[plan[i][0]] for i in (HOLE, N_CARDS-1, 7)]
        groups.extend([[plan[i][0] for i, seat in enumerate(r["marks"]["seats"]) if seat == spot]
                       for spot in range(7)])
        entry = r["entry"]
        ordered = all(n in entry for n in cards) and all(
            max(entry[n] for n in a) < min(entry[n] for n in b) for a, b in zip(groups, groups[1:]))
        under = sum(1 for k in range(1, len(groups))
                    if max(loc[n][2] for n in groups[k]) < min(loc[m][2] for g in groups[:k] for m in g))
        check("Yeni kart destenin altına girdi (alttan besleme)", ordered and under == len(groups) - 1,
              f"{under}/{len(groups) - 1} kart grubu (spot başına 1–3 kart) mevcut destenin altına girdi" + ("" if ordered else ", giriş sırası eksik veya hatalı"))

    bx, by = BIN["pos"]
    bw, bl = BIN["inner"]
    half = np.array([CARD["w"], CARD["l"], CARD["t"]]) / 2

    def inside_bin(pose):
        pos, q = pose
        # Project the entire oriented box, allowing 50 microns of contact compliance.
        extent = np.abs(quat_to_mat(q)) @ half
        return (abs(pos[0] - bx) + extent[0] <= bw / 2 + 5e-5
                and abs(pos[1] - by) + extent[1] <= bl / 2 + 5e-5
                and pos[2] + extent[2] <= BIN["top"] and pos[2] - extent[2] >= BIN["floor"] - 5e-5)

    in_bin = [n for n in cards if all(inside_bin(r["snaps"][key][n]) for key in ("dump", "park"))]
    check("Boşaltma dahil temizlik < 5 s, 19 kart kutuda", len(in_bin) == len(cards) and tm["cleanup_total"] < TARGETS["cleanup"],
          f"{tm['cleanup_total']:.2f} s, kutuda {len(in_bin)}/{len(cards)}")

    lift = r["snaps"]["park"]["_feed"]
    check("Yaylı hazne sonraki kartı sundu", abs(lift - N_CARDS*CARD["t"]) < .0001,
          f"platform {lift*1000:.2f} mm yükseldi, haznede {SHOE['capacity']-N_CARDS} kart kaldı")

    pen = r["pen"]
    pair = pen["held_pair"]
    check("Kalıcı gömülme (50 ms) < 0.5 mm", pen["held"] < 0.0005,
          f"{pen['held'] * 1000:.2f} mm" + (f" ({pair[0]}–{pair[1]} @ {pen['held_t']:.2f} s)" if pair else "")
          + f"; tek adımlık çarpma tepe değeri {pen['peak'] * 1000:.2f} mm")
    check("Köpük silindir ezilmesi < 3 mm", r["foam"] < 0.003, f"en fazla {r['foam'] * 1000:.2f} mm")
    return out


def export_geoms(model) -> list[dict]:
    """Every visible geom in its body frame; meshes (scoop floor segments) go out as their bounding box."""
    out = []
    for g in range(model.ngeom):
        gtype = model.geom_type[g]
        pos = np.array(model.geom_pos[g], dtype=float)
        size = np.array(model.geom_size[g], dtype=float)
        if gtype == mujoco.mjtGeom.mjGEOM_MESH:
            rot = quat_to_mat(model.geom_quat[g])
            pos = pos + rot @ model.geom_aabb[g][:3]
            size = np.array(model.geom_aabb[g][3:])
            kind = "box"
        else:
            kind = {int(mujoco.mjtGeom.mjGEOM_BOX): "box", int(mujoco.mjtGeom.mjGEOM_CYLINDER): "cylinder",
                    int(mujoco.mjtGeom.mjGEOM_PLANE): "plane"}.get(int(gtype), "other")
        b = model.geom_bodyid[g]
        out.append({
            "name": model.geom(g).name,
            "body": model.body(b).name if b else "world",
            "type": kind,
            "size": [round(float(v), 6) for v in size],
            "pos": [round(float(v), 6) for v in pos],
            "quat": [round(float(v), 6) for v in model.geom_quat[g]],
            "rgba": [round(float(v), 3) for v in model.geom_rgba[g]],
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--fps", type=int, default=100)
    args = ap.parse_args()
    result = run(fps=args.fps)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, separators=(",", ":")))
    for c in result["checks"]:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"] + " — " + c["detail"])
    tm = result["meta"]["timing"]
    print("deal cycles ms:", [round(c * 1000) for c in tm["deal_cycles"]])
    print(f"frames {len(result['frames'])}, duration {result['meta']['duration']} s -> {args.out}")
    if not all(c["ok"] for c in result["checks"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
