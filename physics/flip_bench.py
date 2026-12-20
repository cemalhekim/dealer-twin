"""Current-limited axes in the original MuJoCo deal. SI except labelled exports.
Run python -m physics.flip_bench CASE; see engineering/README.md for assumptions.
"""

import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from .run_scenario import build_scenario, deal_plan, quat_to_mat, run

DT = 0.00025
OUT = Path("out/flip")
TUNED = {"preload": 1.65, "spring": 1500.0, "mu": 0.55, "pad": 0.0366}
PROTO = dict(TUNED, zdrive=True, advance=0.014, seal=0.004)
QUAL = dict(
    PROTO,
    mass=0.180,
    extend=True,
    compliance=0.50,
    center=0.45,
    wait=0.018,
    limit=True,
    kpa=35,
)
HOT = dict(QUAL, mass=0.205, hot=1.25, bus=0.9, mu=0.45, delay=1, gain=0.90, seal=0.006)
F3 = dict(
    PROTO,
    mass=0.180,
    extend=True,
    compliance=0.50,
    limit=True,
    passive=True,
    preload=0.30,
    spring=4000.0,
    mu=0.48,
    advance=0.020,
    kpa=40,
    draw_time=0.120,
    settling=0.024,
    dwell=0.232,
)
CASES = {
    "draw2": F3,
    "draw0": dict(F3, draw_time=0.095),
    "draw1": dict(F3, draw_time=0.095, seal=0.006),
    "draw3": dict(F3, draw_time=0.140),
    "p6": dict(F3, seal=0.006),
    "p35": dict(F3, kpa=35),
    "pHot": dict(
        F3, hot=1.25, bus=0.9, mu=0.45, delay=1, gain=0.90, seal=0.006, mass=0.205
    ),
    "pFast": dict(F3, dwell=0.0, settling=0.0),
    "pSoft": dict(F3, spring=3000.0, preload=0.20),
    "pSlow": dict(F3, scale=1.65),
    "base_hot": dict(HOT, kpa=20, wait=None),
    "base_lag": dict(QUAL, kpa=20, wait=None, delay=4),
    "base_seal": dict(QUAL, kpa=20, wait=None, seal=0.011),
    "base6": dict(QUAL, kpa=20, wait=None, seal=0.006),
    "base_slow": dict(QUAL, kpa=20, wait=None, scale=1.65),
    "sync": dict(QUAL, wait=0.020),
    "sync_trial": dict(QUAL, wait=0.020, scale=1.65),
    "target_hot": HOT,
    "safe20": dict(
        PROTO, mass=0.180, extend=True, compliance=0.50, center=0.45, limit=True
    ),
    "safe_hot": dict(
        PROTO,
        mass=0.205,
        extend=True,
        hot=1.25,
        bus=0.9,
        mu=0.45,
        delay=1,
        gain=0.90,
        seal=0.006,
        compliance=0.50,
        center=0.45,
        limit=True,
        kpa=35,
    ),
    "limited": dict(PROTO, mass=0.180, extend=True, limit=True),
}


def clip(x, limit):
    return min(limit, max(-limit, x))


class Axis:
    """Equivalent scalar winding, 16 kHz PI with voltage clamp and anti-windup."""

    def __init__(self, r, l, k, bus, peak, quant, wn, delay, hot):
        self.r, self.l, self.k, self.bus, self.peak = r * hot, l, k, bus, peak
        self.quant, self.wn = quant, wn
        self.i = self.integral = self.v = self.filtered = 0.0
        self.queue = [0.0] * delay
        self.previous = None
        self.sat = 0
        self.decay = math.exp(-self.r * DT / 4 / l)
        self.vmax = 0.0

    def step(self, x, v, ref, vel, acc, inertia, drag, k):
        pos = round(x / self.quant) * self.quant
        if self.previous is not None:
            self.filtered += 0.6 * ((pos - self.previous) / DT - self.filtered)
        self.previous = pos
        self.queue.append(
            (
                inertia
                * (
                    acc
                    + self.wn**2 * (ref - pos)
                    + 1.65 * self.wn * (vel - self.filtered)
                )
                + drag * vel
            )
            / self.k
        )
        command = self.queue.pop(0)
        target = clip(command, self.peak)
        self.sat += abs(command) > self.peak
        avg = 0.0
        for _ in range(4):
            e = target - self.i
            # 800 Hz target bandwidth, not a model of proprietary firmware.
            raw = self.l * 5027 * e + self.integral + k * v
            self.v = clip(raw, self.bus)
            self.vmax = max(self.vmax, abs(self.v))
            if abs(raw) < self.bus or raw * e < 0:
                self.integral += self.r * 5027 * e * DT / 4
            inf = (self.v - k * v) / self.r
            prev = self.i
            self.i = inf + (self.i - inf) * self.decay
            avg += (prev + self.i) / 8
        return k * avg


class Bench:
    def __init__(
        self,
        marks,
        mass=0.130,
        preload=2.0,
        spring=2000.0,
        mu=0.8,
        bus=1.0,
        hot=1.0,
        delay=0,
        gain=1.0,
        pad=0.0378,
        zdrive=False,
        advance=0.0,
        seal=0.0,
        scale=1.0,
        extend=False,
        limit=False,
        compliance=0,
        center=0,
        kpa=20,
        passive=False,
        wait=None,
    ):
        self.compliance, self.center = compliance, center
        self.passive = passive
        self.wait = wait
        self.kpa = kpa
        self.limit = limit
        self.broken = False
        self.overloads = []
        self.load = [0.0, 0.0, 0.0]
        self.extend = extend
        self.advance, self.seal, self.scale = advance, seal, scale
        self.touch = {}
        self.pad_end = pad
        self.zdrive = zdrive
        self.z = Axis(5.6, 0.0059, 6.7, 60 * 0.9 * bus, 4.4, 1e-6, 400, delay, hot)
        self.marks = marks
        self.mass, self.preload, self.spring, self.mu, self.gain = (
            mass,
            preload,
            spring,
            mu,
            gain,
        )
        self.rot = Axis(
            6.45,
            0.00112,
            0.0299,
            36 * 0.85 * bus,
            1.8,
            2 * math.pi / 16384,
            420,
            delay,
            hot,
        )
        self.lin = Axis(10.1, 0.0037, 10.1, 60 * 0.90 * bus, 4.0, 1e-6, 500, delay, hot)
        self.log = []
        self.reaction = 0.0
        self.pull = self.pull_time = self.shear = 0.0

        self.contact = np.zeros(6)
        self.cache = None

    def initialize(self, d):
        d.joint("hinge").qpos[0] = 0.87
        d.joint("zpad").qpos[0] = 0.036

    def release(self, on):
        if not on:
            self.broken = False
        return self.limit and self.broken

    def sealed(self, name, t):
        first, last = self.touch.get(name, (t, t))
        if t - last > DT * 1.5:
            first = t
        self.touch[name] = first, t
        return t - first >= self.seal - 1e-8

    def configure(self, xml):
        root = ET.fromstring(xml)
        if self.compliance:
            for eq in root.findall("./equality/weld"):
                if eq.get("name").startswith("vac_"):
                    eq.set("solimp", f"{self.compliance} .90 .002")
            for name in ("finger_lo", "finger_up_g", "finger_lo_cham", "finger_cham"):
                g = root.find(f".//geom[@name='{name}']")
                pos = g.get("pos").split()
                pos[2] = str(float(pos[2]) + self.center * 0.001)
                g.set("pos", " ".join(pos))
        for name in ("flip", "feed"):
            old = root.find(f"./actuator/position[@name='{name}']")
            old.tag = "motor"
            old.attrib.clear()
            old.attrib.update(name=name, joint=name)
        if self.zdrive:
            pad = root.find("./actuator/position[@name='pad']")
            pad.tag = "motor"
            pad.attrib.clear()
            pad.attrib.update(name="pad", joint="zpad")
            root.find(".//joint[@name='zpad']").attrib.update(armature="0.025")

        def joint(n):
            return root.find(f".//joint[@name='{n}']")

        joint("feed").attrib.update(armature="0", damping="1.5", range="-.00355 .01555")
        joint("flip").attrib.update(
            armature=str((6.82 + 10) * 1e-7), damping="0.000015"
        )
        joint("clamp").attrib.update(
            stiffness=str(self.spring), springref=str(-self.preload / self.spring)
        )
        root.find(".//default[@class='fingerc']/geom").set(
            "friction", f"{self.mu} .01 .0001"
        )
        root.find(".//geom[@name='servo_f']").set("mass", str(self.mass - 0.04 - 0.014))
        if self.passive:
            from .passive import retrofit

            retrofit(root, self.spring, self.preload)
        return ET.tostring(root, encoding="unicode")

    def control(self, m, d, s):
        if self.cache is None:
            self.cache = [(d.joint(n), d.actuator(n)) for n in ("feed", "flip")]
            self.fingers = {
                m.geom(n).id
                for n in ("finger_lo", "finger_lo_cham", "finger_up_g", "finger_cham")
            }
            self.cards = {m.geom(n + "_g").id for n, *_ in deal_plan()}
            self.upper = {m.geom(n).id for n in ("finger_up_g", "finger_cham")}
            self.pad = m.geom("pad_g").id
            self.keys = [m.equality("vac_" + n).id for n, *_ in deal_plan()]
        t = d.time

        def ref(name):
            a = s.ctrl_at(name, t - DT)
            b = s.ctrl_at(name, t)
            c = s.ctrl_at(name, t + DT)
            return b, (c - a) / (2 * DT), (c - 2 * b + a) / DT**2

        (fj, fa), (rj, ra) = self.cache
        x, v = fj.qpos[0], fj.qvel[0]
        q, w = rj.qpos[0], rj.qvel[0]
        xr, xv, xa = ref("feed")
        qr, qv, qa = ref("flip")
        a, b, c = s.tool_at(max(0, t - DT)), s.tool_at(t), s.tool_at(t + DT)
        acc = (
            (c[0] - 2 * b[0] + a[0]) * math.sin(b[3])
            - (c[1] - 2 * b[1] + a[1]) * math.cos(b[3])
        ) / DT**2
        acc += (0.075 - x) * (math.remainder(c[3] - a[3], 2 * math.pi) / (2 * DT)) ** 2
        # Interpolate approximate normalized Kf from Moticont force-stroke graph.
        k = 10.1 * self.gain * (1 - 0.12 * ((x + 0.00355 - 0.007) / 0.00955) ** 2)
        fa.ctrl[0] = self.lin.step(x, v, xr, xv, xa + acc, 0.180, 1.5, k)
        ra.ctrl[0] = self.rot.step(q, w, qr, qv, qa, 3e-6, 0.000015, self.rot.k)
        if self.zdrive:
            zj = d.joint("zpad")
            zd = zj.qvel[0]
            cmd = clip(6000 * (s.ctrl_at("pad", t) - zj.qpos[0]) - 60 * zd, 12.0)
            d.actuator("pad").ctrl[0] = self.z.step(
                0.0, zd, 0.0, 0.0, cmd, 1.0, 0.0, 6.7
            )
        self.row = [
            t,
            x,
            xr,
            v,
            self.lin.i,
            fa.ctrl[0],
            q,
            qr,
            w,
            self.rot.i,
            ra.ctrl[0],
            acc,
        ]

    def probe(self, m, d, s):
        up = lo = pad = 0.0
        for j in range(d.ncon):
            c = d.contact[j]
            a, b = c.geom1, c.geom2
            g = b if a in self.cards else a if b in self.cards else -1
            if g in self.fingers or g == self.pad:
                mj.mj_contactForce(m, d, j, self.contact)
                if g == self.pad:
                    pad += self.contact[0]
                elif g in self.upper:
                    up += self.contact[0]
                else:
                    lo += self.contact[0]
        self.load = [0.0, 0.0, 0.0]
        # Equality 0 is the arm weld; the only additional weld is the card.
        if (
            d.nefc >= 12
            and d.efc_type[6] == mj.mjtConstraint.mjCNSTR_EQUALITY
            and d.efc_id[6] in self.keys
        ):
            # Weld residual is pad minus card. Negative world-Z pulls card up.
            if -d.efc_force[8] > self.pull:
                self.pull, self.pull_time = float(-d.efc_force[8]), d.time
            lateral = math.hypot(*d.efc_force[6:8])
            self.shear = max(self.shear, lateral)
            pull = max(0.0, -d.efc_force[8])
            # Screening thresholds only. Never infer the actual seal from a weld.
            demand = math.hypot(pull, lateral / 0.5)
            self.load = [pull, lateral, demand]
            if demand > 23 * self.kpa / 60 * 0.4 and not self.broken:
                self.overloads.append((d.time, demand))
                self.broken = True
            self.reaction = max(self.reaction, float(np.linalg.norm(d.efc_force[6:9])))
        if self.passive:
            if not hasattr(self, "trace_ids"):
                from .run_scenario import HOLE

                names = [n for n, *_ in deal_plan()]
                names.insert(
                    next(
                        j
                        for j, (t, _) in enumerate(self.marks["flips"])
                        if t == self.marks["turn_start"]
                    ),
                    names.pop(HOLE),
                )
                self.trace_ids = [d.body(n) for n in names]
                self.origin = d.body("tool")
                self.phase = 0
            if (
                self.phase + 1 < len(self.trace_ids)
                and d.time > self.marks["flips"][self.phase][1] + 0.002
            ):
                self.phase += 1
            card = self.trace_ids[self.phase]
            inv = self.origin.xmat.reshape(3, 3).T
            pose = [
                *(1000 * (inv @ (card.xpos - self.origin.xpos))),
                *(inv @ card.xmat.reshape(3, 3)).flat,
            ]
        self.log.append(
            self.row
            + [
                up,
                lo,
                pad,
                d.joint("clamp").qpos[0],
                sum((j + 1) * on for j, on in enumerate(d.eq_active[self.keys])),
                d.joint("zpad").qpos[0],
                d.joint("zpad").qvel[0],
                d.actuator("pad").force[0],
                self.z.i,
            ]
            + [
                0.0 if self.passive and n == "cam" else d.actuator(n).force[0]
                for n in ("scoop", "gate", "roller", "guide", "feeder", "cam")
            ]
            + self.load
            + ([d.joint("lower").qpos[0], *pose] if self.passive else [])
        )


def schedule(case):
    cfg = CASES[case].copy()
    s, m = build_scenario(
        cfg.pop("dwell", 0.0), cfg.pop("draw_time", 0.095), cfg.pop("settling", 0.0)
    )
    driver = Bench(m, **cfg)

    def travel(p):
        if driver.advance and abs(p - 0.05) < 1e-8:
            return 0.04935 if driver.extend else 0.0486
        return driver.pad_end if abs(p - 0.0378) < 1e-8 else p

    s.ctrl["pad"] = [(t, u, travel(a), travel(b)) for t, u, a, b in s.ctrl["pad"]]
    if driver.advance:
        s.ctrl["pad"] = [
            (t - driver.advance, u - driver.advance, a, b)
            if abs(b - driver.pad_end) < 1e-9
            else (t, u, a, b)
            for t, u, a, b in s.ctrl["pad"]
        ]
    if driver.wait is not None:

        def retime(t):
            return next(
                (
                    pick + driver.wait
                    for pick in m["picks"]
                    if abs(t - pick + 0.007) < 1e-6
                ),
                t,
            )

        s.ctrl["vacuum"] = [
            (retime(t), retime(u), a, b) for t, u, a, b in s.ctrl["vacuum"]
        ]
    if driver.extend:
        s.ctrl["feed"] = [
            (t, u + 0.008 if a > b else u, a, b) for t, u, a, b in s.ctrl["feed"]
        ]
        s.ctrl["cam"] = [
            (t + 0.008, u + 0.008, a, b)
            if any(abs(t - start - 0.222) < 1e-6 for start, _ in m["flips"])
            else (t, u, a, b)
            for t, u, a, b in s.ctrl["cam"]
        ]
    if driver.scale != 1:
        # Stretch only the long arm transits. Keep the 232 ms flip and final
        # placement stroke at their original durations.
        intervals = [
            (a, b)
            for a, b, _, _ in s.tool
            if a < m["settle"] and any(abs(b - a - v) < 1e-6 for v in (0.260, 0.155))
        ]

        def shift(t):
            return t + sum(
                (b - a) * (driver.scale - 1) for a, b in intervals if t >= b - 0.026
            )

        s.tool = [(shift(t), shift(u), f, timing) for t, u, f, timing in s.tool]
        for name, seq in s.ctrl.items():
            s.ctrl[name] = [(shift(t), u + (shift(t) - t), a, b) for t, u, a, b in seq]
        for k, v in m.items():
            if isinstance(v, float):
                m[k] = shift(v)
            elif k in ("arc", "flips"):
                m[k] = (
                    [(shift(a), shift(b)) for a, b in v]
                    if k == "flips"
                    else tuple(map(shift, v))
                )
            elif k in ("release", "picks", "requests"):
                m[k] = list(map(shift, v))
    if driver.passive:
        s.ctrl.pop("cam", None)
    return s, m, driver


def bench(case, stop=None):
    s, m, driver = schedule(case)
    raw = run(
        fps=10, script=(s, m), drive=driver, probe=driver.probe, t_stop=stop or m["end"]
    )["raw"]
    log = np.array(driver.log)
    OUT.mkdir(exist_ok=True, parents=True)
    np.save(OUT / (case + ".npy"), log)
    return report(case, driver, raw, log)


def report(case, driver, raw, log):
    t, x, xr, _v, i, f, q, _qr, w, a, tau, _acc, up, lo, pad, _gap, vac = log.T[:17]
    from .run_scenario import HOLE

    order = [i + 1 for i in range(len(driver.marks["flips"])) if i != HOLE]
    order.insert(
        next(
            i
            for i, (start, _) in enumerate(driver.marks["flips"])
            if start == driver.marks["turn_start"]
        ),
        HOLE + 1,
    )
    results = []
    for j, (start, end) in enumerate(driver.marks["flips"]):
        if t[-1] < end:
            break

        def peak(y, l=0, r=0.232, start=start):
            return float(np.max(np.abs(y[(t >= start + l) & (t < start + r)])))

        def at(y, ms, start=start):
            return float(y[round((start + ms / 1000) / DT)])

        results.append(
            {
                "start": start,
                "feed_mm": 1000 * at(x, 30),
                "back_mm": 1000 * at(x, 232),
                "angle_deg": math.degrees(at(q, 172)),
                "speed172": at(w, 172),
                "jaw40": min(at(up, 40), at(lo, 40)),
                "card": order[j],
                "pickup": at(vac, 39) == order[j],
                "jaw50": min(at(up, 50), at(lo, 50)),
                "regrip": at(vac, 195) == order[j],
                "contact_ms": next(
                    (
                        round((r[0] - start) * 1000, 3)
                        for r in log[
                            round((start + 0.172) / DT) : round((start + 0.196) / DT)
                        ]
                        if r[16] == order[j]
                    ),
                    None,
                ),
                "jaw_N": max(peak(up), peak(lo)),
                "pad_N": peak(pad),
                "peak_N": peak(f),
                "peak_mNm": 1000 * peak(tau),
                "travel_mm": 1000 * peak(x - xr),
            }
        )
    errs = []
    for snap, (n, px, py, _, _, face) in zip(raw["release_snap"], deal_plan()):
        p, r = snap[n]
        errs.append(
            {
                "name": n,
                "mm": 1000 * math.hypot(p[0] - px, p[1] - py),
                "face_ok": bool(quat_to_mat(r)[2, 2] * (1 if face else -1) > 0.99),
            }
        )

    def stats(ax, y):
        return {
            "peak_A": float(max(abs(y))),
            "rms_A": float(np.sqrt(np.mean(y * y))),
            "volts": ax.vmax,
            "limit_ms": ax.sat * DT * 1000,
        }

    res = {
        "case": case,
        "linear": stats(driver.lin, i),
        "servo": stats(driver.rot, a),
        "flips": results,
        "cards": errs,
        "min_mm": float(x.min() * 1000),
        "max_mm": float(x.max() * 1000),
        "rpm": float(max(abs(w)) * 30 / math.pi),
        "vacuum_N": float(raw["f_vac"]),
        "clamp_N": float(raw["f_clamp"]),
        "turn": raw["marks"].get("turn"),
    }
    res["overloads"] = driver.overloads
    res["flip_demand_N"] = max(
        (
            max(log[round(st / DT) : round(en / DT), 29])
            for st, en in driver.marks["flips"]
            if en < t[-1]
        ),
        default=0.0,
    )
    res.update(pull_N=driver.pull, pull_s=driver.pull_time, shear_N=driver.shear)
    res["weld_peak_N"] = driver.reaction
    res["pad_peak_N"] = float(max(pad))
    res["aux"] = {
        name: float(max(abs(y)))
        for name, y in zip(
            [
                "z_m",
                "z_mps",
                "z_N",
                "z_A",
                "hinge_Nm",
                "gate_Nm",
                "roller_Nm",
                "guide_Nm",
                "feeder_Nm",
                "cam_N",
            ],
            log.T[17:],
        )
    }
    if driver.zdrive:
        res["z"] = stats(driver.z, log[:, 20])
    if len(raw["release_snap"]) == 19 and "park" in raw["snaps"]:
        from .run_scenario import evaluate

        res["round"] = evaluate(
            raw,
            [n for n, *_ in deal_plan()],
            driver.preload + (driver.spring * 0.00015 if driver.passive else 0.0),
            driver.mu,
        )
    (OUT / (case + ".json")).write_text(json.dumps(res, indent=2))
    print(
        case,
        res["linear"],
        res["servo"],
        res["min_mm"],
        res["max_mm"],
        results[:1],
        max([e["mm"] for e in errs], default=0),
    )
    return res


if __name__ == "__main__":
    bench(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None)
