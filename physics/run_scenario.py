"""Run the gripper scenario in MuJoCo, check it, and record it for the 3D viewer.

    .venv/bin/python -m physics.run_scenario            # checks + gripper3d/data/scenario.json
    .venv/bin/python -m physics.run_scenario --speed 1  # real-time-speed tool path (default slowed)

Phases: pick from the shoe box (vacuum) -> place at S4 -> uncover slide ->
hole-card reveal with the scoop lip -> sweep S4..S7 with the intake roller ->
dump into the discard bin. Every phase ends with a physical check.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import mujoco
import numpy as np

from .scene import (BIN, CARD, HINGE, PAD, HOLE_CARD, LIP_IN_TOOL, NAP, SCOOP, SHOE, UP_CARD, build_mjcf, spot_card)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "gripper3d" / "data" / "scenario.json"


# ----------------------------------------------------------------------------- geometry helpers

def yaw_quat(yaw: float) -> np.ndarray:
    return np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)])


def lip_to_tool(lip_xy, yaw, z_lip=0.0, sink=NAP):
    """Tool position that puts the scoop lip (scoop at 0 rad) at lip_xy, `sink` metres into the felt nap."""
    lx, lz = LIP_IN_TOOL
    c, s = math.cos(yaw), math.sin(yaw)
    return (lip_xy[0] - (c * lx), lip_xy[1] - (s * lx), z_lip - lz - sink)


def lip_offset(phi):
    """Lip tip (x, z) in the tool frame with the scoop hinge at `phi` rad (positive lifts the lip)."""
    ox = HINGE[0] - SCOOP["reach"] * math.cos(phi) - SCOOP["drop"] * math.sin(phi)
    oz = HINGE[2] + SCOOP["reach"] * math.sin(phi) - SCOOP["drop"] * math.cos(phi)
    return ox, oz


def lip_tool_phi(lx, ly, lz, phi):
    """Tool pose (yaw 0) that puts the lip tip at (lx, ly, lz) with the scoop hinge at `phi` rad."""
    ox, oz = lip_offset(phi)
    return (lx - ox, ly, lz - oz, 0.0)


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)  # quintic: zero velocity and acceleration at the ends


# ----------------------------------------------------------------------------- scenario


class Script:
    """Piecewise schedule of tool pose and actuator set-points."""

    def __init__(self):
        self.tool = []      # (t0, t1, pose0, pose1) with pose = (x, y, z, yaw) or a callable(u)
        self.ctrl = {}      # name -> list of (t0, t1, v0, v1)
        self.captions = []  # (t0, t1, title, text)
        self.t = 0.0
        self.pose = (-0.25, 0.30, 0.12, 0.0)

    def go(self, pose, dur, path=None):
        self.tool.append((self.t, self.t + dur, self.pose, pose, path))
        self.pose = pose
        self.t += dur

    def wait(self, dur):
        self.go(self.pose, dur)

    def set(self, name, value, dur=0.0, at=None):
        t0 = self.t if at is None else at
        seq = self.ctrl.setdefault(name, [])
        v0 = seq[-1][3] if seq else 0.0
        seq.append((t0, t0 + dur, v0, value))

    def caption(self, t0, t1, title, text):
        self.captions.append({"t0": round(t0, 3), "t1": round(t1, 3), "title": title, "text": text})

    def tool_at(self, t):
        for t0, t1, p0, p1, path in self.tool:
            if t0 <= t <= t1:
                u = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
                if path:
                    return path((t - t0) / (t1 - t0))
                return tuple(a + (b - a) * u for a, b in zip(p0, p1))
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


def build_scenario(slow: float):
    """Returns (script, table_cards). `slow` stretches every duration for readability."""
    S = Script()
    T = lambda d: d * slow  # noqa: E731

    table_cards = []
    for spot, n in ((0, 2), (1, 1), (2, 2), (4, 2), (5, 2), (6, 3)):
        for i in range(n):
            x, y, yaw = spot_card(spot, i)
            table_cards.append((f"card_s{spot + 1}_{i}", x, y, yaw, True, i))
    table_cards.append(("card_up", UP_CARD[0], UP_CARD[1], 0.0, True))
    table_cards.append(("card_hole", HOLE_CARD[0], HOLE_CARD[1], 0.0, False))

    travel_z = 0.15
    sx, sy = SHOE["pos"]
    card_top = SHOE["stack_top"] + CARD["t"]
    dock_z = card_top + 0.025 + 0.005             # pads (retracted) 5 mm above the top card
    pick_ext = 0.005 + 0.0006                     # 0.6 mm preload into the card

    S.set("scoop", 0.87)                          # scoop folded up (50 deg) while dealing
    S.wait(T(0.6))
    for k, pad in enumerate(("padA", "padB", "padC")):   # each pad has its own Z axis
        S.set(pad, 0.012, T(0.3), at=S.t + T(0.35) * k)
        S.set(pad, 0.0, T(0.3), at=S.t + T(0.35) * k + T(0.45))
    S.wait(T(2.0))
    S.caption(0, S.t, "0 · Uç aparat", "3 vakum pedi, her biri kendi voice-coil Z ekseninde (A, B, C sırayla iner). Solda menteşeli faraş ve ağzında köpük çekme silindiri.")

    # 1. pick from the shoe box
    t = S.t
    S.go((sx, sy, travel_z, 0.0), T(1.2))
    S.go((sx, sy, dock_z, 0.0), T(0.6))
    S.caption(t, S.t, "1 · Deste kutusu", "Karıştırılmış kartlar krupiye bölgesindeki kutuda yüzü yukarı durur; kutunun yalnız üst ağzı açıktır. Aparat ağzın üstüne gelir.")
    t = S.t
    S.set("padB", pick_ext, T(0.25))
    S.wait(T(0.3))
    S.set("vacuum", 1.0, T(0.05))
    S.wait(T(0.25))
    S.set("padB", 0.0, T(0.25))
    S.wait(T(0.3))
    S.go((sx, sy, travel_z, 0.0), T(0.6))
    S.caption(t, S.t, "2 · Vakumla alma", "B pedi 5,6 mm iner (0,6 mm ön baskı), vakum açılır, tek kart kalkar. 50×70 mm ped kartın içinde sızdırmaz oturur; üstteki 72×98 mm kapak kartın yüzünü taşırken gizler.")

    # 2. place at S4
    t = S.t
    px, py, pyaw = spot_card(3, 0)
    place_z = 0.060
    S.go((px, py, travel_z, pyaw), T(1.4))
    S.go((px, py, place_z, pyaw), T(0.5))
    card_bottom = place_z - 0.025 - CARD["t"]
    S.set("padB", card_bottom + 0.0006, T(0.3))
    S.wait(T(0.45))
    S.set("vacuum", 0.0, T(0.05))
    S.wait(T(0.25))
    S.set("padB", 0.0, T(0.25))
    S.wait(T(0.3))
    S.caption(t, S.t, "3 · Yerleştirme", "Kart S4 kutusuna indirilir, hafifçe bastırılır, vakum kesilir ve ped yukarı çekilir. Kart keçe üstünde düz yatar.")
    t = S.t
    S.go((px, py - 0.04, place_z, pyaw), T(0.6))
    S.go((px, py - 0.04, travel_z, pyaw), T(0.4))
    S.caption(t, S.t, "4 · Kartı açma", "Aparat krupiyeye doğru 40 mm çekilir: kartın önce oyuncu tarafındaki köşesi açığa çıkar.")
    place_check_t = S.t

    # 3. hole-card reveal with the scoop lip (scoop mouth faces -x, yaw 0)
    t = S.t
    hx, hy = HOLE_CARD
    near_edge = hx + CARD["w"] / 2
    pre = (*lip_to_tool((near_edge + 0.012, hy), 0.0), 0.0)
    S.go((pre[0], pre[1], pre[2] + 0.03, 0.0), T(1.4))
    S.set("scoop", 0.0, T(0.6), at=S.t - T(0.7))
    S.go(pre, T(0.5))
    S.caption(t, S.t, "5 · Faraş açılır", "Servo menteşe faraşı 50°'den 0°'a indirir. İnce PTFE bıçak keçe tüyünün 0,6 mm içinde ilerler.")
    t = S.t
    # tilt the scoop 19 deg about the lip tip: the floor behind the tip goes level, the roller clears the card
    phi = 0.33
    tip_x0, tip_z = near_edge + 0.012, -NAP
    S.set("scoop", phi, T(0.5))
    S.go(lip_tool_phi(tip_x0, hy, tip_z, phi), T(0.5),
         path=lambda u: lip_tool_phi(tip_x0, hy, tip_z, phi * smooth(u)))
    insert = 0.006
    S.go(lip_tool_phi(near_edge - insert, hy, tip_z, phi), T(0.6))
    # page turn: the lip tip follows a circle about the far edge (the pivot)
    pivot = hx - CARD["w"] / 2
    rc = CARD["w"] - insert

    def turn(u):
        a = math.radians(110) * smooth(u)
        return lip_tool_phi(pivot + rc * math.cos(a), hy, tip_z + rc * math.sin(a), phi)

    S.go(turn(1.0), T(1.6), path=turn)
    S.wait(T(0.4))
    S.go((S.pose[0] + 0.04, S.pose[1], travel_z, 0.0), T(0.7))
    S.set("scoop", 0.0, T(0.4), at=S.t - T(0.5))
    S.caption(t, S.t, "6 · Hole card açma", "Faraş 19° geriye yatar, bıçak kapalı kartın kenarının altına 6 mm girer. Uç, kartın uzak kenarı etrafında bir yay çizer: kart sayfa gibi döner ve yüzü yukarı düşer.")
    flip_check_t = S.t

    # 4. cleanup: start in the middle (dealer cards), go to the start of the arc, sweep S1 -> S7
    t = S.t
    mid_y = HOLE_CARD[1]
    m0 = (*lip_to_tool((0.105, mid_y), 0.0), 0.0)       # yaw 0: mouth faces -x
    m1 = (*lip_to_tool((-0.105, mid_y), 0.0), 0.0)
    S.go((m0[0], m0[1], travel_z, 0.0), T(0.8))
    S.go(m0, T(0.5))
    S.set("roller", -80.0, T(0.3))
    S.go(m1, T(0.21 / 0.30))
    S.caption(t, S.t, "7 · Ortadan başla", "Temizlik ortadan başlar: faraş krupiye kartlarının (açık kart ve çevrilen hole card) altına girer, silindir onları içeri çeker.")

    r = 0.645
    th0, th1 = math.radians(-80), math.radians(80)

    def sweep_pose(u):
        th = th0 + (th1 - th0) * u
        lip = (r * math.sin(th), r * math.cos(th))
        yaw = math.pi - th                                 # mouth faces the direction of travel
        x, y, z = lip_to_tool(lip, yaw)
        return (x, y, z, yaw)

    t = S.t
    start = sweep_pose(0.0)
    S.set("scoop", 0.25, T(0.3))                           # lip up while carrying the first cards
    S.go((m1[0], m1[1], travel_z, 0.0), T(0.5))
    S.go((start[0], start[1], travel_z, start[3]), T(1.2))
    S.set("scoop", 0.0, T(0.3))
    S.go(start, T(0.5))
    S.caption(t, S.t, "8 · Yayın başına", "Aparat kartları içinde tutarak yayın başına (S1) gider ve döner; faraşın ağzı yay yönüne bakar.")
    t = S.t
    arc_len = r * (th1 - th0)
    sweep_speed = 0.30
    S.go(sweep_pose(1.0), T(arc_len / sweep_speed), path=sweep_pose)
    sweep_end_t = S.t
    S.caption(t, S.t, "9 · Süpürme S1→S7", f"0,30 m/s ile {arc_len:.1f} m'lik yay (gerçek hızda {arc_len / sweep_speed:.1f} s): bıçak kartların altına girer, yaylı köpük silindir onları içeri çeker.")

    # 5. dump into the bin
    t = S.t
    S.set("scoop", 0.35, T(0.4))
    end = S.pose
    S.go((end[0], end[1], 0.27, end[3]), T(0.6))
    bx, by = BIN["pos"]
    dump_yaw = math.pi
    dump_phi = -1.0
    ox, oz = lip_offset(dump_phi)
    # yaw pi: tool -x points to world +x. Tilted lip 30 mm short of the bin centre, 25 mm above the rim
    over = (bx - 0.03 + ox, by, BIN["top"] + 0.025 - oz, dump_yaw)
    S.go(over, T(1.4))
    S.set("roller", 25.0, T(0.2))
    S.set("scoop", dump_phi, T(0.6))
    S.wait(T(0.6))
    # two short shakes along the mouth axis free cards that rest against the side walls
    for _ in range(3):
        S.go((over[0] + 0.015, over[1], over[2], dump_yaw), 0.12)
        S.go(over, 0.12)
    S.wait(T(0.6) + 1.2)
    S.caption(t, S.t, "10 · Boşaltma", "Atık kutusunun üstünde faraş ağız aşağı 57° döner, silindir dışarı döner, üç kısa sarsıntı; kartlar kayıp kutuya düşer.")
    t = S.t
    S.set("roller", 0.0, T(0.2))
    S.set("scoop", 0.87, T(0.6))
    S.wait(T(0.7))
    S.go((-0.25, 0.30, 0.12, 0.0), T(1.4))
    S.caption(t, S.t, "11 · Hazır", "Faraş katlanır, aparat başlangıç noktasına döner ve bir sonraki tura hazırdır.")
    S.wait(T(0.5))

    checkpoints = {"place": place_check_t, "flip": flip_check_t, "sweep": sweep_end_t, "end": S.t}
    return S, table_cards, checkpoints


# ----------------------------------------------------------------------------- simulation + checks


def quat_to_mat(q):
    m = np.zeros(9)
    mujoco.mju_quat2Mat(m, np.asarray(q, dtype=float))
    return m.reshape(3, 3)


def run(slow: float, fps: int = 60, probe=None) -> dict:
    script, table_cards, cp = build_scenario(slow)
    xml = build_mjcf(table_cards)
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    tool_mocap = model.body("tool_target").mocapid[0]
    card_names = ["card_deal"] + [c[0] for c in table_cards]
    actuators = ["padA", "padB", "padC", "scoop", "roller"]
    act_id = {a: model.actuator(a).id for a in actuators}
    pad_geom = model.geom("padB_g").id
    held = {"card": None, "max_force": 0.0, "prev_v": None}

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
        """Suction: weld pad B to the card it touches while the vacuum is on."""
        on = script.ctrl_at("vacuum", t) > 0.5
        if on and held["card"] is None:
            for i in range(data.ncon):
                con = data.contact[i]
                if pad_geom in (con.geom1, con.geom2) and con.dist < 0.0005:
                    other = con.geom2 if con.geom1 == pad_geom else con.geom1
                    name = model.body(model.geom_bodyid[other]).name
                    if name in card_names:
                        eq = model.equality(f"vac_{name}").id
                        rp, rq = relpose("padB", name)
                        model.eq_data[eq][3:6] = rp
                        model.eq_data[eq][6:10] = rq
                        model.eq_data[eq][10] = 1.0
                        data.eq_active[eq] = 1
                        held["card"] = name
                        break
        elif not on and held["card"] is not None:
            data.eq_active[model.equality(f"vac_{held['card']}").id] = 0
            held["card"] = None
            held["prev_v"] = None
        if held["card"] is not None:  # force the pad must hold: m * (a - g)
            v = data.body(held["card"]).cvel[3:].copy()
            if held["prev_v"] is not None:
                a = (v - held["prev_v"]) / model.opt.timestep
                f = CARD["mass"] * np.linalg.norm(a - model.opt.gravity)
                held["max_force"] = max(held["max_force"], f)
            held["prev_v"] = v

    def apply(t):
        x, y, z, yaw = script.tool_at(t)
        data.mocap_pos[tool_mocap] = (x, y, z)
        data.mocap_quat[tool_mocap] = yaw_quat(yaw)
        for a in actuators:
            data.ctrl[act_id[a]] = script.ctrl_at(a, t)
        vacuum(t)

    apply(0.0)
    mujoco.mj_forward(model, data)
    tracked = ["tool", "padA", "padB", "padC", "scoop", "roller"] + card_names
    frames, snaps = [], {}
    dt = model.opt.timestep
    every = max(1, round(1.0 / fps / dt))
    t_end = cp["end"]
    max_speed, max_foam, step = 0.0, 0.0, 0
    pen_series, pen_pairs = [], []
    while data.time < t_end:
        apply(data.time)
        mujoco.mj_step(model, data)
        step += 1
        if probe:
            probe(model, data)
        step_pen, step_pair = 0.0, None
        for i in range(data.ncon):
            con = data.contact[i]
            g1, g2 = model.geom(con.geom1).name, model.geom(con.geom2).name
            if "roller_g" in (g1, g2):
                max_foam = max(max_foam, -con.dist)
                continue
            if con.dist < -step_pen:
                step_pen = -con.dist
                step_pair = (g1, g2)
        pen_series.append(step_pen)
        pen_pairs.append(step_pair)
        for n in card_names:
            v = np.linalg.norm(data.body(n).cvel[3:])
            max_speed = max(max_speed, v)
        for key, tc in cp.items():
            if key not in snaps and data.time >= tc:
                snaps[key] = {n: (data.body(n).xpos.copy(), data.body(n).xquat.copy()) for n in card_names}
                snaps[key]["_scoop"] = (data.body("scoop").xpos.copy(), data.body("scoop").xquat.copy())
        if step % every == 0:
            frames.append({
                "t": round(data.time, 4),
                "b": [[round(float(v), 5) for v in (*data.body(n).xpos, *data.body(n).xquat)] for n in tracked],
                "c": {"vacuum": 1 if held["card"] else 0,
                      **{a: round(float(data.ctrl[act_id[a]]), 4) for a in ("roller", "scoop", "padB")}},
            })

    # penetration: impacts (a card dropping into the bin) give one-step spikes; what matters
    # physically is penetration that persists, so take the worst value held for 50 ms
    pen = np.asarray(pen_series)
    win = max(1, round(0.05 / dt))
    held_pen = np.lib.stride_tricks.sliding_window_view(pen, win).min(axis=1)
    k = int(held_pen.argmax())
    k_pair = k + int(pen[k:k + win].argmin())
    pen_info = {"held": float(held_pen[k]), "held_pair": pen_pairs[k_pair], "held_t": k * dt,
                "peak": float(pen.max()), "peak_pair": pen_pairs[int(pen.argmax())]}
    checks = evaluate(snaps, card_names, max_speed, pen_info)
    checks.append({"name": "Köpük silindir ezilmesi < 3 mm", "ok": bool(max_foam < 0.003), "detail": f"en fazla {max_foam * 1000:.2f} mm"})
    cap = PAD["x"] * PAD["y"] * 0.8 * 20_000 * 0.4   # sealed area inside the foam lip x 20 kPa x safety 0.4
    checks.insert(0, {"name": "Vakum tutma kuvveti yeterli", "ok": bool(held["max_force"] < cap),
                      "detail": f"gereken en fazla {held['max_force']:.3f} N (ivme dahil); 50×70 mm sızdırmaz alanda −20 kPa, %40 emniyetle {cap:.1f} N"})
    geoms = export_geoms(model)
    return {"meta": {"slow": slow, "fps": fps, "timestep": dt, "duration": round(t_end, 3), "mujoco": mujoco.__version__,
                     "tracked": tracked, "cards": card_names},
            "geoms": geoms, "frames": frames, "captions": script.captions, "checks": checks}


def evaluate(snaps, card_names, max_speed, pen) -> list[dict]:
    out = []

    def check(name, ok, detail):
        out.append({"name": name, "ok": bool(ok), "detail": detail})

    # placement
    pos, q = snaps["place"]["card_deal"]
    tx, ty, _ = spot_card(3, 0)
    err = math.hypot(pos[0] - tx, pos[1] - ty) * 1000
    normal_z = quat_to_mat(q)[2, 2]
    check("Kart S4'e yerleşti (±3 mm)", err < 3.0 and pos[2] < 0.002, f"hata {err:.2f} mm, z {pos[2] * 1000:.2f} mm")
    check("Yerleşen kart düz ve yüzü yukarı", normal_z > 0.999, f"yüzey normali z = {normal_z:.4f}")

    # flip
    pos, q = snaps["flip"]["card_hole"]
    nz = quat_to_mat(q)[2, 2]
    check("Hole card yüzü yukarı döndü", nz > 0.99, f"normal z = {nz:.3f}")
    check("Açılan kart masada yatıyor", pos[2] < 0.002, f"z {pos[2] * 1000:.2f} mm, x {pos[0] * 1000:.0f} mm")
    up_pos, _ = snaps["flip"]["card_up"]
    check("Açık kart (up card) yerinden oynamadı", math.hypot(up_pos[0] - UP_CARD[0], up_pos[1] - UP_CARD[1]) < 0.002,
          f"kayma {math.hypot(up_pos[0] - UP_CARD[0], up_pos[1] - UP_CARD[1]) * 1000:.2f} mm")

    # sweep: every player card inside the scoop volume
    sp, sq = snaps["sweep"]["_scoop"]
    R = quat_to_mat(sq)
    swept = [n for n in card_names if n.startswith("card_s") or n in ("card_deal", "card_up", "card_hole")]
    inside = []
    for n in swept:
        p, _ = snaps["sweep"][n]
        local = R.T @ (p - sp)
        if -0.135 < local[0] < 0.005 and abs(local[1]) < 0.077 and -0.05 < local[2] < 0.02:
            inside.append(n)
    check("Süpürmede masadaki bütün kartlar faraşa girdi", len(inside) == len(swept), f"{len(inside)}/{len(swept)}")

    # dump: every swept card in the bin
    bx, by = BIN["pos"]
    bw, bl = BIN["inner"]
    in_bin = [n for n in swept if abs(snaps["end"][n][0][0] - bx) < bw / 2 and abs(snaps["end"][n][0][1] - by) < bl / 2
              and snaps["end"][n][0][2] < BIN["top"]]
    check("Boşaltmada bütün kartlar atık kutusuna düştü", len(in_bin) == len(swept), f"{len(in_bin)}/{len(swept)}")
    left = [n for n in swept if n not in in_bin]
    if left:
        out[-1]["detail"] += " · dışarıda: " + ", ".join(f"{n}@({snaps['end'][n][0][0]:.3f},{snaps['end'][n][0][1]:.3f},{snaps['end'][n][0][2]:.3f})" for n in left)

    check("Simülasyon kararlı (kart hızı < 3 m/s)", max_speed < 3.0, f"en yüksek kart hızı {max_speed:.2f} m/s")
    pair = pen["held_pair"]
    check("Kalıcı gömülme (50 ms) < 0.5 mm", pen["held"] < 0.0005,
          f"{pen['held'] * 1000:.2f} mm" + (f" ({pair[0]}–{pair[1]} @ {pen['held_t']:.2f} s)" if pair else "")
          + f"; tek adımlık çarpma tepe değeri {pen['peak'] * 1000:.2f} mm")
    return out


def export_geoms(model) -> list[dict]:
    """Every visible geom in its body frame; meshes (the convex scoop floor) go out as their bounding box."""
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
    ap.add_argument("--slow", type=float, default=2.0, help="stretch factor for the tool path (1 = design speed)")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    result = run(args.slow, fps=30)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, separators=(",", ":")))
    for c in result["checks"]:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"] + " — " + c["detail"])
    print(f"frames {len(result['frames'])}, duration {result['meta']['duration']} s -> {args.out}")
    if not all(c["ok"] for c in result["checks"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
