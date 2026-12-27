"""MuJoCo model of the cell: torque driven two-link arm with elastic joints, drum with eight pads, platter loader, lid, scoop, bending cards."""
import math
import numpy as np
import mujoco
from .params import P, DEG, NP, pad_ang
from .robot import ik


def card_xml(p, i, pos):
    n = p.n_seg; l = p.card_w / n
    k = p.card_E * p.card_l * p.card_t ** 3 / 12 / l
    seg = f'<geom class="card" size="{l/2:.6f} {p.card_l/2} {p.card_t/2}" mass="{p.card_m/n:.8f}"/>'
    s = f'<body name="c{i}" pos="{pos[0]} {pos[1]} {pos[2]}"><freejoint name="c{i}"/>{seg}'
    for j in range(1, n):
        s += (f'<body name="c{i}_{j}" pos="{l:.6f} 0 0"><joint name="c{i}_{j}" type="hinge" axis="0 1 0" pos="{-l/2:.6f} 0 0" '
              f'stiffness="{k:.6f}" springref="{p.warp/(n-1):.6f}" damping="{k*2.0e-4:.3e}"/>{seg}')
    return s + '</body>' * n


def flex(p):
    """Spring rates of the two joints so that the first mode in the middle of the work area is f_flex."""
    q2 = float(ik(p, 0.3, 0.35)[1])
    m = p.m_tool
    A = p.I1 + (p.m2 + m) * p.L1**2 - ARM1; B = p.I2 + m * p.L2**2; C = (p.m2 * p.c2 + m * p.L2) * p.L1; c = math.cos(q2)
    M = np.array([[A + B + 2*C*c, B + C*c], [B + C*c, B]]); K = np.diag([2.5, 1.0])
    w = np.sqrt(np.linalg.eigvals(np.linalg.solve(M, K)).real.min())
    k = (2 * math.pi * p.f_flex / w) ** 2
    return 2.5 * k, k, 2 * p.z_flex / (2 * math.pi * p.f_flex)


ARM1 = 0.40
SC_LOW = 0.019         # underside of the raised scoop


def box(cls, c, h, ang=0.0, extra=''):
    return f'<geom class="{cls}" type="box" size="{h[0]:.5f} {h[1]:.5f} {h[2]:.5f}" pos="{c[0]:.5f} {c[1]:.5f} {c[2]:.5f}" euler="0 0 {ang:.6f}" {extra}/>'


def felt(p):
    x0, x1, y0, y1 = p.slot; h = 0.01; a = 0.187
    def r(xa, xb, ya, yb): return box('felt', ((xa+xb)/2, (ya+yb)/2, p.felt_dz - h), ((xb-xa)/2, (yb-ya)/2, h))
    s = r(-1.2, 1.2, .337, 1.2) + r(a, 1.2, y1, .337) + r(-1.2, -.262, 0, .337) + r(-.262, -a, .045, .337) + r(a, x0, -.5, y1) + r(x1, 1.2, -.5, y1) + r(x0, x1, -.5, y0)
    cx, cy = (x0+x1)/2, (y0+y1)/2; w, d = (x1-x0)/2, (y1-y0)/2
    s += box('felt', (cx, cy, -.215), (w+.04, d+.04, .005))                                                         # floor of the discard box
    for sx in (-1, 1): s += box('felt', (cx+sx*(w+.012), cy, -.115), (.010, d+.02, .094))
    for sy in (-1, 1): s += box('felt', (cx, cy+sy*(d+.012), -.115), (w+.02, .010, .094))
    return s


def build(p: P, n_cards=24, seats=True):
    shelf = [(1.7 + 0.12 * (i % 6), -0.6 + 0.12 * (i // 6), 0.02 - .25) for i in range(n_cards)]
    k1, k2, zt = flex(p)
    Ic2 = p.I2 - p.m2 * p.c2**2
    pads = nests = rails = scoop = ''
    for k in range(NP):
        a = pad_ang(k); x, y = p.ring_r * math.cos(a), p.ring_r * math.sin(a); e = a - math.pi / 2
        pads += (f'<body name="pad{k}" pos="{x:.6f} {y:.6f} {p.z_carry + p.card_t:.6f}" euler="0 0 {e:.6f}" gravcomp="1"><joint name="pad{k}" type="slide" axis="0 0 1" range="-0.045 0.001" damping="0.4"/>'
                 f'<geom name="pad{k}" class="pad" type="box" size="0.028 0.040 0.002" pos="0 0 0.002" mass="{p.pad_m}"/></body>')
        nests += f'<body name="nest{k}" pos="{x:.6f} {y:.6f} 0" euler="0 0 {e:.6f}"><geom name="nest{k}" class="guide" solref="0.0015 1.2" solimp="0.99 0.999 0.0002" type="box" size="0.0325 0.046 0.002" pos="0 0 -0.002" mass="0.01"/></body>'
        for sx in (-1, 1): 
            c, s = math.cos(e), math.sin(e); u, v = sx * .0333, 0
            rails += box('guide', (x + c*u - s*v, y + s*u + c*v, .0005), (.0010, .045, .0015), e)
        rails += box('guide', (x + math.cos(a) * (-.0455), y + math.sin(a) * (-.0455), .0005), (.010, .001, .0015), e)
    n = 18; h = p.sc_half * DEG; R = p.sc_R; L = 2 * R * math.tan(h / n) + .0006
    for j in range(n):
        b = -h + 2 * h * (j + .5) / n                                                  # wall centre line is the local +x axis of the scoop
        scoop += box('blade', ((R + .001) * math.cos(b), (R + .001) * math.sin(b), .012), (.001, L / 2, .012), b, 'mass="0.018"')
    f = p.feed_deg * DEG; fx, fy = math.cos(f), math.sin(f); fe = f - math.pi / 2
    at = lambda r, z=0.0: f'{p.ld[0] + fx*r:.6f} {p.ld[1] + fy*r:.6f} {p.ld_z + z:.6f}'
    t = p.card_t; g = 0.0011
    cas = (box('guide', (0, 0, g + .001), (.0335, .0455, .001)) + box('guide', (0, 0, -g - .001), (.0335, .0455, .001))
           + ''.join(box('guide', (sx * .0332, 0, 0), (.001, .0455, g)) for sx in (-1, 1))
           + ''.join(box('guide', (0, sy * .0462, sz * (g + .0016)), (.0335, .0012, .001)) for sy in (-1, 1) for sz in (-1, 1)))
    shoe = (f'<body name="bay" pos="{at(p.f_shoe, .0012)}" euler="0 0 {fe:.6f}"><joint name="bay" type="slide" axis="1 0 0" damping="4"/>'
            + ''.join(box('stack', (dx, 0, -.0005 - .06), (.0315, .044, .06), 0, 'mass="0.75"') for dx in (0, .110))
            + ''.join(box('guide', (dx + sx * .0335, 0, 0), (.001, .044, .003), 0, 'mass="0.05"') for dx in (0, .110) for sx in (-1, 1)) + '</body>')
    ld = p.ld
    lid = ''
    for s, name in ((1, 'lidA'), (-1, 'lidB')):
        ax = (-fy * s, fx * s)                                                          # the leaves travel at right angles to the feed line
        ang = math.atan2(ax[1], ax[0]); body = ''
        for j in range(4):                                                              # half disc from strips
            x0, x1 = .185 * j / 4, .185 * (j + 1) / 4; body += box('guide', ((x0+x1)/2, 0, 0), ((x1-x0)/2, math.sqrt(.185**2 - ((x0+x1)/2)**2), .0008), 0, 'mass="0.03"')
        lid += f'<body name="{name}" pos="{ld[0]} {ld[1]} -0.0042" euler="0 0 {ang:.6f}" gravcomp="1"><joint name="{name}" type="slide" axis="1 0 0" damping="1"/>{body}</body>'
    xml = f'''<mujoco model="tambur8">
<compiler angle="radian" autolimits="true"/>
<option timestep="{p.dt}" integrator="implicitfast" density="1.2" viscosity="1.8e-5" cone="elliptic" impratio="{p.impratio}" noslip_iterations="{p.noslip}" iterations="30" ls_iterations="20"><flag sleep="enable"/></option>
<size memory="400M"/>
<default>
 <geom solref="{p.card_sol} 1" solimp="0.97 0.995 0.0001"/>
 <default class="card"><geom type="box" contype="1" conaffinity="1" friction="{p.mu_cc} 0.0005 0.00001" condim="3"/></default>
 <default class="felt"><geom solref="0.004 1.6" contype="2" conaffinity="1" friction="{p.mu_felt} 0.0005 0.00001" priority="1"/></default>
 <default class="pad"><geom solref="0.0015 1.2" solimp="0.99 0.999 0.0002" contype="4" conaffinity="1" friction="{p.mu_pad} 0.001 0" priority="2"/></default>
 <default class="guide"><geom contype="4" conaffinity="1" friction="{p.mu_guide} 0 0" priority="1"/></default>
 <default class="stack"><geom contype="4" conaffinity="1" friction="{p.mu_cc} 0 0" priority="1"/></default>
 <default class="blade"><geom contype="4" conaffinity="1" friction="{p.mu_blade} 0 0" priority="1"/></default>
</default>
<worldbody>
 {felt(p)}
 <geom name="shelf" type="plane" size="0 0 1" pos="0 0 -0.25" contype="2" conaffinity="1"/>
 <body name="m1" pos="{p.base[0]} {p.base[1]} 0" gravcomp="1"><inertial pos="0 0 0" mass="0.01" diaginertia="1e-4 1e-4 1e-4"/><joint name="q1" type="hinge" axis="0 0 1" armature="{ARM1}"/>
 <body name="l1" gravcomp="1"><inertial pos="{p.L1/2} 0 0.4" mass="{(p.I1-ARM1)/(p.L1**2/3):.4f}" diaginertia="0.2 0.2 {(p.I1-ARM1)/4:.5f}"/><joint name="f1" type="hinge" axis="0 0 1" stiffness="{k1:.1f}" damping="{k1*zt:.4f}"/>
  <body name="m2" pos="{p.L1} 0 0" gravcomp="1"><inertial pos="0 0 0" mass="0.01" diaginertia="1e-4 1e-4 1e-4"/><joint name="q2" type="hinge" axis="0 0 1" armature="{p.Ja2}"/>
  <body name="l2" gravcomp="1"><inertial pos="{p.c2} 0 0.45" mass="{p.m2}" diaginertia="0.2 0.2 {Ic2:.5f}"/><joint name="f2" type="hinge" axis="0 0 1" stiffness="{k2:.1f}" damping="{k2*zt:.4f}"/>
   <body name="quill" pos="{p.L2} 0 0" gravcomp="1"><inertial pos="0 0 0.4" mass="{p.m_quill}" diaginertia="0.01 0.01 0.0002"/><joint name="z3" type="slide" axis="0 0 1" armature="3.0"/>
   <body name="drum" gravcomp="1"><inertial pos="0 0 0.05" mass="{p.m_drum + p.m_extra - NP*p.pad_m - .324:.4f}" diaginertia="0.008 0.008 {max(.002, p.J_drum - NP*p.pad_m*p.ring_r**2 - .324*R*R):.5f}"/><joint name="q4" type="hinge" axis="0 0 1" armature="0.006"/>
    {pads}
    <body name="scoop" pos="0 0 {SC_LOW}" euler="0 0 {math.pi/8:.6f}" gravcomp="1"><joint name="scoop" type="slide" axis="0 0 1" range="{p.felt_dz+p.lip-SC_LOW-p.z_sweep:.5f} 0.001" solreflimit="0.001 1" solimplimit="0.98 0.999 0.0001" damping="3"/>{scoop}</body>
   </body></body></body></body></body></body>
 <body name="platter" pos="{ld[0]} {ld[1]} {p.ld_z}"><joint name="pl" type="hinge" axis="0 0 1" armature="0.004"/><geom type="cylinder" size="0.05 0.002" pos="0 0 -0.006" contype="0" conaffinity="0" mass="0.3"/>{rails}{nests}</body>
 <body name="cas" pos="{at(p.f_cas, t/2 + g + .0004)}" euler="0 0 {fe:.6f}"><joint name="casz" type="slide" axis="0 0 1" armature="0.02"/><joint name="cas" type="hinge" axis="0 1 0" armature="2e-5"/>{cas}</body>
 {shoe}{lid}
 <body name="paddle" pos="{p.flip_x} {p.dealer_y} {p.felt_dz + .00005:.6f}"><joint name="paddle" type="hinge" axis="0 1 0" range="-0.02 3.2" damping="0.002" armature="1e-4"/>
   <geom name="paddle" contype="8" conaffinity="1" friction="0.5 0.001 0" priority="1" type="box" size="0.0315 0.042 0.001" pos="{p.hole_x - p.flip_x} 0 -0.001" mass="0.02"/></body>
 {''.join(card_xml(p, i, shelf[i]) for i in range(n_cards))}
</worldbody>
<equality>{''.join(f'<weld name="h{k}" body1="pad{k}" body2="c0" active="false" solref="0.001 1" solimp="0.98 0.998 0.0002" torquescale="1"/><weld name="g{k}" body1="nest{k}" body2="c0" active="false" solref="0.001 1" solimp="0.98 0.998 0.0002" torquescale="1"/>' for k in range(NP))}</equality>
<actuator>
 <motor name="q1" joint="q1"/><motor name="q2" joint="q2"/><motor name="z3" joint="z3"/><motor name="q4" joint="q4"/>
 {''.join(f'<motor name="pad{k}" joint="pad{k}"/>' for k in range(NP))}
 {''.join(f'<adhesion name="v{k}" body="pad{k}" ctrlrange="0 1" gain="{p.vac}"/>' for k in range(NP))}
 {''.join(f'<adhesion name="n{k}" body="nest{k}" ctrlrange="0 1" gain="{p.nest_vac}"/>' for k in range(NP))}
 <motor name="scoop" joint="scoop"/><motor name="pl" joint="pl"/><motor name="cas" joint="cas"/><motor name="casz" joint="casz"/><motor name="lidA" joint="lidA"/><motor name="lidB" joint="lidB"/><motor name="bay" joint="bay"/>
 <position name="paddle" joint="paddle" kp="6" kv="0.12" forcerange="-1.2 1.2"/>
 <adhesion name="vac" body="paddle" ctrlrange="0 1" gain="3.0"/>
</actuator></mujoco>'''
    return mujoco.MjModel.from_xml_string(xml)
