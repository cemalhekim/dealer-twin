"""Kinematic GX10 transfer in the elbow configuration used by hardware.js."""
import math
import numpy as np

FIRST, SECOND, BASE_Y = 0.45, 0.40, -0.145


def joints(point):
    x, y = point[0], point[1] - BASE_Y
    c = (x*x + y*y - FIRST**2 - SECOND**2) / (2 * FIRST * SECOND)
    elbow = math.acos(c)
    shoulder = math.atan2(y, x) - math.atan2(SECOND * math.sin(elbow), FIRST + SECOND * c)
    # Continuous shoulder angle about the +Y home direction across the -X ray.
    return np.array([math.pi / 2 + math.remainder(shoulder - math.pi / 2, math.tau), elbow])


# GX Rev.11 pp.476, 482, PTP speeds. XY is combined, not per motor.
LIMITS = np.array([11., 2.35, math.radians(2400)])
# Scenario, NOT Epson PTP acceleration specifications.
NOMINAL = (100., 30., math.radians(22000))


def ease(t, a=0.25):
    """Cosine speed ramps with a constant-speed middle section."""
    t = min(1., max(0., t))
    if t > 0.5:
        return 1 - ease(1 - t, a)
    if t < a:
        return (t - a / math.pi * math.sin(math.pi * t / a)) / (2 * (1 - a))
    return (t - a / 2) / (1 - a)


def profile(a, b, yaw_delta, acc):
    # Derivatives wrt normalized time. Include centripetal acceleration on
    # curved paths. Scale time by velocity and sqrt(acceleration) constraints.
    d1, d2 = b - a
    df = d1 + d2
    d4 = yaw_delta - df
    t = np.linspace(0, 1, 1001)
    best = None
    for ramp in (.15, .20, .25, .30, .35, .40, .45, .50):
        r = np.minimum(t, 1-t)
        phase = np.minimum(r/ramp, 1) * math.pi
        v = (1 - np.cos(phase)) / (2 * (1-ramp))
        dv = np.sin(phase) * math.pi * np.sign(.5-t) / (2*ramp*(1-ramp))
        u = (r - ramp/math.pi*np.sin(phase) + np.maximum(0, r-ramp)) / (2*(1-ramp))
        u = np.where(t > .5, 1-u, u)
        link = SECOND * np.exp(1j * (a[1] + d2*u))
        tangent = FIRST*d1 + link*df
        curvature = FIRST*d1**2 + link*df**2
        speed = np.array([np.max(abs(tangent*v)), .124*v.max(), abs(d4)*v.max()])
        accel = np.array([np.max(abs(1j*tangent*dv - curvature*v**2)),
                          .124*abs(dv).max(), abs(d4)*abs(dv).max()])
        seconds = max(max(speed/LIMITS), math.sqrt(max(accel/acc)))
        # Cup clearance and placement stroke also constrain short transfers.
        candidate = (max(23, math.ceil(seconds*100)), seconds, ramp)
        if best is None or candidate < best:
            best = candidate
    return best[0], best[2]


def transfer(start, end, yaw_delta, acc, returning=False):
    a, b = joints(start), joints(end)
    duration, ramp = profile(a, b, yaw_delta, acc)
    # Endpoints at the cell are 110 mm above the floor. Finish the last
    # 25 mm of lift in flight and start the next descent while approaching.
    for i in range(1, duration + 1):
        u = ease(i / duration, ramp)
        shoulder, elbow = a + (b - a) * u
        forearm = shoulder + elbow
        cruise = max(start[2], end[2], .163)
        up, down = (14, 6) if returning else (6, 14)
        z = (start[2] + (cruise-start[2])*ease(i/up)
             + (end[2]-cruise)*ease((i-duration+down)/down))
        yield np.array([
            FIRST * math.cos(shoulder) + SECOND * math.cos(forearm),
            BASE_Y + FIRST * math.sin(shoulder) + SECOND * math.sin(forearm),
            z,
        ]), u


def audit(frames, meta):
    """Finite differences of the rendered tool, including transitions and reveal."""
    idx = meta["tracked"].index("tool")
    end = meta["marks"]["legs"][-1][1]
    p = np.array([f["b"][idx] for f in frames[:end]])
    q = np.array([joints(v) for v in p])
    j4 = np.unwrap(2 * np.arctan2(p[:, 6], p[:, 3]) - q.sum(axis=1))
    axes = np.c_[p[:, :3], j4, q]

    def peak(order):
        d = np.diff(axes, order, axis=0) * meta["fps"]**order
        return np.max(np.c_[np.linalg.norm(d[:, :2], axis=1), abs(d[:, 2:])], axis=0)

    v, a = peak(1), peak(2)
    return dict(speed_ok=bool(np.all(v[:3] <= LIMITS)),
                speed=v.tolist(), accel=a.tolist(), limits=LIMITS.tolist())
