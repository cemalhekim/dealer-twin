"""MuJoCo model: channels, ramps, turning loop, driven exit nips, belts, discard box and bending cards."""
import math
import numpy as np
import mujoco
from .params import P, DEG, ramp_shape
from . import net

HW = 0.0005            # guide wall half thickness
R_LOW, R_UP = 0.005, 0.006
BELT = (0.012, 0.195, 0.219)          # belt start, belt end, end of the fixed strip, from the exit nip
BELT_D = 0.300


LEAD = .004      # opening of the lead-in at the top of each lane side

def card_xml(p, i, pos):
    n = p.n_seg; l = p.card_w / n; k = p.card_E * p.card_l * p.card_t ** 3 / 12 / l
    seg = f'<geom class="card" size="{l/2:.6f} {p.card_l/2} {p.card_t/2}" mass="{p.card_m/n:.8f}"/>'
    s = f'<body name="c{i}" pos="{pos[0]} {pos[1]} {pos[2]}"><freejoint name="c{i}"/>{seg}'
    for j in range(1, n):
        s += (f'<body name="c{i}_{j}" pos="{l:.6f} 0 0"><joint name="c{i}_{j}" type="hinge" axis="0 1 0" pos="{-l/2:.6f} 0 0" '
              f'stiffness="{k:.6f}" damping="{k*p.card_damp:.3e}"/>{seg}')
    return s + '</body>' * n


def bx(name, x0, x1, y0, y1, z0, z1, cls='wall', rot=''):
    return f'<geom name="{name}" class="{cls}" type="box" size="{abs(x1-x0)/2:.6f} {abs(y1-y0)/2:.6f} {abs(z1-z0)/2:.6f}" pos="{(x0+x1)/2:.6f} {(y0+y1)/2:.6f} {(z0+z1)/2:.6f}" {rot}/>'


def shell(name, path, s0, s1, y, gap, step=0.005, sides=(1, -1), hw=0.0455, ht=HW):
    """Guide walls on both sides of a path, as short flat pieces whose inner corners meet."""
    n = max(1, round((s1 - s0) / step)); o = []
    ss = np.linspace(s0, s1, n + 1); pt = np.array([path.at(s) for s in ss])
    tn = np.array([[np.interp(s, path.s, path.t[:, k]) for k in (0, 2)] for s in ss]); tn /= np.linalg.norm(tn, axis=1)[:, None]
    for sd in sides:
        q = pt[:, (0, 2)] + sd * np.stack([-tn[:, 1], tn[:, 0]], 1) * np.array([gap(s, sd) if callable(gap) else gap for s in ss])[:, None]
        # on the hollow side every piece runs on up to 7 mm behind its neighbours, so a card edge never meets the end face of a piece
        h_ = .004; turn = [0.0 if n < 2 else (lambda t0, t1: t0[0] * t1[1] - t0[1] * t1[0])(*[np.array([np.interp(v, path.s, path.t[:, j]) for j in (0, 2)]) for v in (s - h_, s + h_)]) * sd for s in ss]
        for k in range(1, n):
            u, v = q[k] - q[k - 1], q[k + 1] - q[k]; turn[k] = (u[0] * v[1] - u[1] * v[0]) / np.linalg.norm(u) / np.linalg.norm(v) * sd
        ext = [.0025 if u < 0 else min(.0025, 2e-5 / max(u, 1e-9)) for u in turn]       # on the round side at most 0.02 mm of step
        def run(k, w):                                       # how far a piece may go on past node k: 7 mm if the wall stays hollow that far
            j = k + 2 * w; return .0070 if 0 < j < n and all(turn[i] < -1e-3 for i in (k, k + w, j)) else ext[k]
        for k in range(n):
            a, b = q[k], q[k + 1]; d = b - a; L = np.linalg.norm(d); d /= L; ea, eb = run(k, -1), run(k + 1, 1); a, b = a - d * ea, b + d * eb; L += ea + eb; c = (a + b) / 2 + sd * np.array([-d[1], d[0]]) * ht
            o.append(f'<geom name="{name}{"u" if sd>0 else "l"}{k}" class="wall" type="box" size="{L/2:.6f} {hw} {ht}" pos="{c[0]:.6f} {y} {c[1]:.6f}" euler="0 {-math.atan2(d[1],d[0]):.6f} 0"/>')
    return ''.join(o)


def build(p: P, n_cards):
    z, g, xh = p.z0, p.gap, p.x_hub; G = []
    th, a, Lr, dx = ramp_shape(p)
    ys = p.card_l / 2 + 0.0012; xs_ = p.card_w / 2 + 0.0012; T = 0.0015
    mouth = lambda s, sd: g + max(0.0, s - (Lr - .020)) / .014 * (.0024 if sd > 0 else .0015)      # opens toward the exit nip, so a returning tail finds the channel
    lo = lambda n, x0, x1, y0, y1: G.append(bx(n, x0, x1, y0, y1, z - g - 0.004, z - g))
    up = lambda n, x0, x1, y0, y1: G.append(bx(n, x0, x1, y0, y1, z + g, z + g + 2 * HW))
    xmin, xmax = xh - 3 * p.pitch - 0.075, xh + 3 * p.pitch + p.split + 0.09
    fl = 0.014; co = 0.003           # length of the lead-ins, corner set-back
    def flare(n, x, y, ax, sgn_out, sgn_side):
        """Lead-in at a crossing: 14 mm long, opens 3 mm. (x, y): narrow end, ax: travel axis, sgn_out: side of the crossing."""
        an = math.atan2(0.003, fl); L = math.hypot(fl, .003) / 2
        if ax == 'x':
            c = (x - sgn_out * fl / 2, y + sgn_side * (.0015 + HW)); e = -sgn_out * sgn_side * an
            G.append(f'<geom name="{n}" class="wall" type="box" size="{L:.6f} {HW} 0.003" pos="{c[0]:.6f} {c[1]:.6f} {z}" euler="0 0 {e:.6f}"/>')
        else:
            c = (x + sgn_side * (.0015 + HW), y - sgn_out * fl / 2); e = sgn_out * sgn_side * an
            G.append(f'<geom name="{n}" class="wall" type="box" size="{HW} {L:.6f} 0.003" pos="{c[0]:.6f} {c[1]:.6f} {z}" euler="0 0 {e:.6f}"/>')
    def lane_walls(tag, y, x0, x1, ztop):
        for sd in (1, -1):
            yy = y + sd * ys
            for nm, a0, a1 in (('L', x0, xh - xs_ - fl - co), ('R', xh + xs_ + fl + co, x1)):
                # upright side, then a lead-in that opens by LEAD: a card lying up to 3 deg askew on the belt is centred while it is drawn back into the slot
                zl, zh = -.018, -.0065; ang = math.atan2(LEAD, zh - zl); hl = math.hypot(LEAD, zh - zl) / 2
                G.append(bx(f'{tag}s{nm}{sd}', a0, a1, yy, yy + sd * 2 * HW, z - .004, zl + .0003))
                G.append(f'<geom name="{tag}l{nm}{sd}" class="wall" type="box" size="{(a1-a0)/2:.6f} {HW} {hl+.0003:.6f}" pos="{(a0+a1)/2:.6f} {yy + sd*(LEAD/2 + HW*math.cos(ang)):.6f} {(zl+zh)/2 - HW*math.sin(ang):.6f}" euler="{-sd*ang:.6f} 0 0"/>')
                G.append(bx(f'{tag}t{nm}{sd}', a0, a1, yy + sd * LEAD, yy + sd * (LEAD + 2 * HW), zh - .0003, ztop))
            flare(f'{tag}fL{sd}', xh - xs_ - fl - co, yy, 'x', -1, sd); flare(f'{tag}fR{sd}', xh + xs_ + fl + co, yy, 'x', 1, sd)
    for row in 'AB':
        y = net.rowy(p, row)
        lo(f'{row}lo', xmin, xmax, y - ys, y + ys); lane_walls(row, y, xmin, xmax, -0.002)
        x = xmin
        for s in range(7):
            xs = xh + (s - 3) * p.pitch + p.split
            up(f'{row}up{s}', x, xs, y - ys, y + ys); G.append(bx(f'G_{row}{s}_flat', xs, xs + .025, y - ys, y + ys, z + g, z + g + 2 * HW)); x = xs + .025
            q = net.join(*net.ramp(p, xs, y)); G.append(shell(f'G_{row}{s}_ramp', q, 0, .025, y, g, ht=.0015)); G.append(shell(f'{row}r{s}', q, .025, Lr - .006, y, mouth, step=.0045, ht=.0012))
        up(f'{row}up7', x, xmax, y - ys, y + ys)
    y = p.y_d; xs = xh + p.split; q = net.join(*net.ramp(p, xs, y))
    lo('Dlo', p.x_loop, xs, y - ys, y + ys); up('Dup', p.x_loop, xs, y - ys, y + ys); lane_walls('D', y, -.40, -.105, -0.002)
    sm, g0 = p.R * th, .032; lp = net.join(*net.loop(p, y)); g2 = p.gap_loop
    G.append(shell('Drup', q, 0, Lr - .006, y, mouth, step=.0045, ht=.0012, sides=(1,))); G.append(shell('Drlo', q, 0, sm - g0, y, g, sides=(-1,))); G.append(shell('Drhi', q, sm, Lr - .006, y, mouth, step=.0045, ht=.0012, sides=(-1,)))
    G.append(shell('G_D7_ramp', q, sm - g0, sm, y, g, sides=(-1,), ht=.0015))
    G.append(shell('loopi', lp, 0, lp.L - g0, y, g2, sides=(1,)) + shell('loop', lp, 0, lp.L - g0, y, g2, sides=(-1,), ht=.002)); G.append(shell('loopE', lp, lp.L - g0, lp.L, y, g2, sides=(-1,), ht=.002)); G.append(shell('G_D7_chute', lp, lp.L - g0, lp.L - .006, y, g2, sides=(1,)))
    for sd in (1, -1): yy = y + sd * ys; G.append(bx(f'loopS{sd}', -.375, -.105, yy, yy + sd * .002, -.182, z - .004))       # side plates of the loop, flush with the lane above
    # trunk
    y_end = p.y_disc + p.card_l / 2 + 0.0015
    lo('Tlo', xh - xs_, xh + xs_, .095, p.y_disc - .0455); up('Tup', xh - xs_, xh + xs_, .095, p.y_disc - .040)
    seg = [(.095, p.y_d), (p.y_d, p.y_b), (p.y_b, p.y_a), (p.y_a, None)]
    for k, (y0, y1) in enumerate(seg):
        a0 = y0 + (ys + fl + co if k else 0); a1 = y1 - ys - fl - co if y1 else p.y_disc - .046
        for sd in (1, -1):
            xx = xh + sd * xs_
            if a1 > a0: G.append(bx(f'T{k}s{sd}', xx, xx + sd * 2 * HW, a0, a1, z - .004, z + .004))
            if a1 > a0 or True:
                if k and a1 > a0: flare(f'T{k}fa{sd}', xx, a0, 'y', 1, sd)
                if y1 and a1 > a0: flare(f'T{k}fb{sd}', xx, a1, 'y', -1, sd)
    # stripper fingers between the upper wheels: carry the upper guide on to the nip, so a returning tail cannot climb over it
    for row, s, x, y in net.exits(p):
        q = net.join(*net.ramp(p, xh + (s - 3 if row != 'D' else 0) * p.pitch + p.split, y)); e = q.at(Lr - .0065); n_ = np.array([-math.sin(a), 0, math.cos(a)])
        A = np.array([e[0], 0, e[2]]) + n_ * mouth(Lr - .0065, 1); Z = np.array([x, 0, p.z_nip]) - .001 * np.array([math.cos(a), 0, math.sin(a)]) + n_ * .0042
        d_ = Z - A; L_ = np.linalg.norm(d_); d_ /= L_; c = (A + Z) / 2 + .0012 * np.array([-d_[2], 0, d_[0]])
        G.append(f'<geom name="strp_{row}{s}" class="wall" type="box" size="{L_/2+1.5e-4:.6f} 0.0455 0.0012" pos="{c[0]:.6f} {y} {c[2]:.6f}" euler="0 {-math.atan2(d_[2], d_[0]):.6f} 0"/>')
    # hold-down under the dealer's hood: keeps the nose of a stiff face-down card from rising and showing its face
    x7 = p.nip_x(7); c = ((.012 + .032) / 2, (.0088 + p.hold_z) / 2); an = math.atan2(.0088 - p.hold_z, .020)
    if p.hold_z: G.append(f'<geom name="holdD" class="wall" type="box" size="{math.hypot(.020, .0088 - p.hold_z)/2:.6f} 0.046 {HW}" pos="{x7 + c[0]:.6f} {p.y_d} {c[1] + HW:.6f}" euler="0 {an:.6f} 0"/>')
    # discard box with a lowering floor
    yb0, yb1 = p.y_disc - .0455, y_end
    G.append('<body name="box_floor"><joint name="box_floor" type="slide" axis="0 0 1" armature="5000"/>' + bx('box_floor', xh - .036, xh + .036, yb0, yb1, -.070, -.060, 'felt') + '</body>'); G.append(bx('box_f', xh - .036, xh + .036, yb1, yb1 + .003, -.20, z + .005, 'felt'))
    G.append(bx('box_b', xh - .036, xh + .036, yb0 - .003, yb0, -.20, z - g - .0005))
    for sd in (1, -1): G.append(bx(f'box_s{sd}', xh + sd * (xs_ + .0008), xh + sd * (xs_ + .004), yb0, yb1, -.20, z + .005))
    # belts, fixed strips, exit nips
    B, N, AC = [], [], []
    nx, nz = -math.sin(a), math.cos(a); h = p.card_t / 2
    for row, s, x, y in net.exits(p):
        n = f'{row}{s}'; end = BELT_D if row == 'D' else BELT[1]
        B.append(f'<body name="belt_{n}" pos="0 {y} 0"><joint name="belt_{n}" type="slide" axis="1 0 0" armature="5000"/><geom name="belt_{n}" class="felt" type="box" size="{(end-BELT[0])/2:.5f} 0.0475 0.003" pos="{x+(end+BELT[0])/2:.5f} 0 -0.003" mass="0.05"/></body>')
        # comb between nip and belt: slopes 3.4 deg, flush with the belt, no step in either direction
        sl = math.atan2(.0006, .009); G.append(f'<geom name="lip_{n}" class="wall" type="box" size="0.0046 0.047 {HW}" pos="{x+.0076-HW*math.sin(sl):.6f} {y} {-.0003-HW*math.cos(sl):.6f}" euler="0 {-sl:.6f} 0"/>')
        if row != 'D': G.append(bx(f'strip_{n}', x + BELT[1], x + BELT[2], y - .047, y + .047, -.002, -.0001, 'felt'))
        c0 = (x - nx * (R_LOW + h), p.z_nip - nz * (R_LOW + h)); c1 = (x + nx * (R_UP + h), p.z_nip + nz * (R_UP + h))
        wh = lambda r: ''.join(f'<geom class="roller" type="cylinder" size="{r} 0.006" zaxis="0 1 0" pos="0 {yy} 0" mass="0.004"/>' for yy in (-.026, .026))
        N.append(f'<body name="low_{n}" pos="{c0[0]:.6f} {y} {c0[1]:.6f}"><joint name="low_{n}" type="hinge" axis="0 1 0" armature="0.01"/>{wh(R_LOW)}</body>'
                 f'<body name="up_{n}" pos="{c1[0]:.6f} {y} {c1[1]:.6f}"><joint name="ups_{n}" type="slide" axis="{nx:.6f} 0 {nz:.6f}" range="-0.0002 0.003" limited="true" solreflimit="0.0006 1" solimplimit="0.98 0.995 0.0001" stiffness="200" springref="{-p.preload/200:.6f}" damping="1.2"/>'
                 f'<joint name="up_{n}" type="hinge" axis="0 1 0" armature="0.01"/>{wh(R_UP)}</body>')
    shelf = [(1.7 + .12 * (i % 6), -.6 + .12 * (i // 6), -.2498) for i in range(n_cards)]
    xml = f'''<mujoco model="akis01"><compiler angle="radian" autolimits="true"/>
<option timestep="{p.dt}" integrator="implicitfast" density="1.2" viscosity="1.8e-5" cone="elliptic" impratio="{p.impratio}" iterations="30" ls_iterations="20" sleep_tolerance="0.004"><flag sleep="enable"/></option>
<size memory="400M"/>
<default><geom solref="{p.card_sol} 1" solimp="0.97 0.995 0.0001"/>
 <default class="card"><geom type="box" contype="1" conaffinity="1" friction="{p.mu_cc} 0.0005 0.00001" condim="3"/></default>
 <default class="felt"><geom solref="0.004 1.6" contype="2" conaffinity="1" friction="{p.mu_felt} 0.0005 0.00001" priority="1"/></default>
 <default class="wall"><geom type="box" contype="4" conaffinity="1" friction="{p.mu_guide} 0 0" priority="1"/></default>
 <default class="roller"><geom contype="4" conaffinity="1" friction="{.5*p.mu_roller} 0 0" priority="2" solref="0.0015 1"/></default>
</default>
<worldbody><geom name="shelf" type="plane" size="0 0 1" pos="0 0 -0.25" contype="2" conaffinity="1"/>
{''.join(G)}{''.join(B)}{''.join(N)}{''.join(card_xml(p, i, shelf[i]) for i in range(n_cards))}
</worldbody></mujoco>'''
    return mujoco.MjModel.from_xml_string(xml)
