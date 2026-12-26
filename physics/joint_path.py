"""Joint-space transfers for the selected SCARA (Stäubli TS2-80, Z 400 mm).

Limits are per joint. Speeds are catalogue values, used at 90 %. The TCP
acceleration is not published. It is inferred from the catalogue 25-300-25 mm
cycle (0.30 s with 2 kg) by `cycle_acceleration`, see engineering/scara.md.
"""

import math

import numpy as np

ROBOT = "Stäubli TS2-80"
FIRST, SECOND, BASE_Y = 0.38, 0.42, -0.10
INNER, REACH = 0.178, 0.80
# J1, J2 rad/s · J3 m/s · J4 rad/s
CATALOGUE = np.array([math.radians(550), math.radians(700), 2.1, math.radians(2500)])
USE = 0.90
LIMITS = CATALOGUE * USE


def cycle_acceleration(cycle, blend=0.02):
    """Peak TCP acceleration that a 300 mm leg needs to meet a catalogue cycle.

    Half the round trip is one arch. `blend` seconds of it are not overlapped
    with the vertical moves. Same jerk-limited shape as the transfers (4.71).
    """
    return 4.71 * 0.300 / (cycle / 2 - blend) ** 2


# TCP m/s², J3 m/s², J4 rad/s². J3 and J4 are scenario values, not catalogue data.
NOMINAL = (round(cycle_acceleration(0.30)), 30.0, math.radians(22000))
UP, DOWN = 7, 7


def joints(point):
    x, y = point[0], point[1] - BASE_Y
    c = (x * x + y * y - FIRST**2 - SECOND**2) / (2 * FIRST * SECOND)
    elbow = math.acos(c)
    shoulder = math.atan2(y, x) - math.atan2(
        SECOND * math.sin(elbow), FIRST + SECOND * c
    )
    # Continuous shoulder angle about the +Y home direction across the -X ray.
    return np.array(
        [math.pi / 2 + math.remainder(shoulder - math.pi / 2, math.tau), elbow]
    )


def forward(q):
    forearm = q[0] + q[1]
    return np.array(
        [
            FIRST * math.cos(q[0]) + SECOND * math.cos(forearm),
            BASE_Y + FIRST * math.sin(q[0]) + SECOND * math.sin(forearm),
        ]
    )


def s_curve(t, ramp, fraction=0.15):
    """Integrate a symmetric trapezoidal acceleration ramp. Time is normalized."""
    r = np.minimum(t, 1 - t)
    width = ramp * fraction
    scale = 1 / ((1 - ramp) * (ramp - width) * width)
    # A pulse of constant jerk followed by zero jerk and opposite jerk.
    x = np.maximum(0, r - width)
    y = np.maximum(0, r - ramp + width)
    z = np.maximum(0, r - ramp)
    a = scale * (r - x - y + z)
    v = scale * (r * r - x * x - y * y + z * z) / 2
    u = scale * (r**3 - x**3 - y**3 + z**3) / 6
    return np.where(t > 0.5, 1 - u, u), v, np.sign(0.5 - t) * a


GRID = np.linspace(0, 1, 401)
SHAPES = [(r / 100, *s_curve(GRID, r / 100)) for r in range(20, 51, 2)]


def profile(a, b, yaw_delta, acc=NOMINAL):
    """Shortest common-phase duration in 10 ms ticks and its ramp share."""
    dq = b - a
    df = dq.sum()
    d4 = yaw_delta - df
    best = None
    for ramp, u, v, dv in SHAPES:
        link = SECOND * np.exp(1j * (a[1] + dq[1] * u))
        tangent = FIRST * dq[0] + link * df
        curvature = FIRST * dq[0] ** 2 + link * df**2
        speed = np.abs([dq[0], dq[1], d4]) * v.max() / LIMITS[[0, 1, 3]]
        accel = [
            np.abs(1j * tangent * dv - curvature * v**2).max() / acc[0],
            abs(d4) * np.abs(dv).max() / acc[2],
        ]
        seconds = max(speed.max(), math.sqrt(max(accel)))
        candidate = (max(UP + DOWN, math.ceil(seconds * 100 - 1e-9)), seconds, ramp)
        if best is None or candidate < best:
            best = candidate
    return best[0], best[2]


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def transfer(start, end, yaw_delta, acc=NOMINAL, returning=False):
    """Yield (xyz, phase). The vertical move is finished before the horizontal
    one when leaving the felt and starts after most of it when placing."""
    a, b = joints(start), joints(end)
    duration, ramp = profile(a, b, yaw_delta, acc)
    for i in range(1, duration + 1):
        u = float(s_curve(i / duration, ramp)[0])
        h = smooth(i / UP if returning else (i - duration + DOWN) / DOWN)
        yield np.r_[forward(a + (b - a) * u), start[2] + (end[2] - start[2]) * h], u


def audit(frames, meta):
    """Finite differences of the recorded wrist, deal and complete round."""
    idx = meta["tracked"].index("tool")
    fps = meta["fps"]
    p = np.array([f["b"][idx] for f in frames])
    q = np.array([joints(v) for v in p])
    q[:, 0] = np.unwrap(q[:, 0])
    j4 = np.unwrap(2 * np.arctan2(p[:, 6], p[:, 3]) - q.sum(axis=1))
    axes = np.c_[q, p[:, 2], j4]
    end = meta["marks"]["legs"][-1][1]
    v = np.abs(np.diff(axes, axis=0)) * fps
    tcp = np.linalg.norm(np.diff(p[:end, :2], 2, axis=0), axis=1) * fps**2
    radius = np.hypot(p[:, 0], p[:, 1] - BASE_Y)
    deal, full = v[: end - 1].max(axis=0), v.max(axis=0)
    return {
        "robot": ROBOT,
        "speed_ok": bool(np.all(deal <= LIMITS * 1.001) and np.all(full <= CATALOGUE)),
        "deal_speed": deal.tolist(),
        "full_speed": full.tolist(),
        "catalogue": CATALOGUE.tolist(),
        "tcp_accel": float(tcp.max()),
        "radius": [float(radius.min()), float(radius.max())],
        "j4_span_deg": float(np.degrees(np.ptp(j4))),
        "z_span": float(np.ptp(p[:, 2])),
    }
