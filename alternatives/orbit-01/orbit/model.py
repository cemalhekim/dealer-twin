"""MuJoCo model of the whole cell: torque driven arm, roller feeder, bending cards, flip paddle, sweep blade."""
import math
import numpy as np
import mujoco
from .params import P, DEG

R_ROLL, R_LOW = 0.008, 0.004
HW = 0.002            # guide wall half thickness


SHOE_T, SHOE_Z = 0.030, 0.112   # shoe centre in the head frame


def rot2(a, v):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def card_xml(p, i, pos):
    n, w = p.n_seg, p.card_w
    l = w / n
    k = p.card_E * p.card_l * p.card_t ** 3 / 12 / l
    seg = f'<geom class="card" size="{l/2:.6f} {p.card_l/2} {p.card_t/2}" mass="{p.card_m/n:.8f}"/>'
    # chain grows from the leading edge (-x) to the trailing edge (+x)
    s = f'<body name="c{i}" pos="{pos[0]} {pos[1]} {pos[2]}"><freejoint name="c{i}"/>{seg}'
    for j in range(1, n):
        s += (f'<body name="c{i}_{j}" pos="{l:.6f} 0 0"><joint name="c{i}_{j}" type="hinge" axis="0 1 0" pos="{-l/2:.6f} 0 0" '
              f'stiffness="{k:.6f}" damping="{k*2.0e-4:.3e}"/>{seg}')
    return s + '</body>' * n


def guides(p):
    """Box approximations of the guide walls in the head frame. Group names select the diverter position."""
    out = []
    def wall(name, a, b, side, step=0.0009, gap=p.gap):
        # wall along segment a->b (t,z); inner face lies `gap` away from the path on `side`
        a, b = np.array(a), np.array(b)
        d = b - a; L = np.linalg.norm(d); d = d / L
        nrm = np.array([-d[1], d[0]]) * side
        a = a + nrm * step          # shingled: no upstream facing edge for the card to catch on
        d = b - a; L = np.linalg.norm(d); d = d / L
        nrm = np.array([-d[1], d[0]]) * side
        c = (a + b) / 2 + nrm * (gap + HW)
        ang = math.atan2(d[1], d[0])          # rotate x onto d: about -y
        out.append(f'<geom class="{name}" size="{L/2:.6f} 0.046 {HW}" pos="{c[0]:.6f} 0 {c[1]:.6f}" euler="0 {-ang:.6f} 0"/>')
    T = p.t_throat
    for side in (1, -1):
        # above z = 77 mm these two are the shoe itself: its front plate, and the next card in the stack (drawn 1.6 mm off, really closer)
        wall('throat', (T, p.z_bend + 0.075), (T, 0.077), side)
        wall('throat', (T, 0.077), (T, p.z_nip0 + 0.009), side)
        wall('throat', (T, p.z_nip0 - 0.003), (T, p.z_bend), side)
    b = math.pi / 2 - p.exit_a
    m = 10
    for name, sg in (('rear', -1), ('front', 1)):
        pts = [(T + sg * (p.R_bend - p.R_bend * math.cos(b * k / m)), p.z_bend - p.R_bend * math.sin(b * k / m)) for k in range(m + 1)]
        for k in range(m):
            for side in (1, -1):
                # the outer wall closes in before the exit nip, so a stiff card meets the small roller low enough to be gripped
                outer = side * sg < 0
                f = min(1.0, max(0.0, (k + 1 - (m - p.lead_n)) / p.lead_n))
                wall(name, pts[k], pts[k + 1], side, gap=p.gap + ((p.lead_gap if outer else p.lead_gap_in) - p.gap) * f)
    if p.skirt:
        # shell edges the card can meet, and the plate that keeps a face-down card from springing up
        t0, z0, t1, z1 = p.hold
        L, ang = math.hypot(t1 - t0, z1 - z0), math.atan2(z1 - z0, t1 - t0)
        out.append(f'<geom class="throat" type="box" size="{L/2:.6f} 0.050 0.001" pos="{(t0+t1)/2:.6f} 0 {(z0+z1)/2+.001:.6f}" euler="0 {-ang:.6f} 0"/>')
        for t, z in ((-0.0728, p.rear_edge), (0.0868, 0.008)):
            out.append(f'<geom class="throat" type="box" size="0.0012 0.052 0.012" pos="{t} 0 {z+.012}"/>')
    return ''.join(out)


def nip_xml(p, name, t, z, ang, r_up, r_low):
    """Driven lower roller and sprung upper roller. ang: direction of the path normal (toward the upper roller)."""
    nx, nz = math.cos(ang), math.sin(ang)
    h = p.card_t / 2
    a, b = (t - nx * (r_low + h), z - nz * (r_low + h)), (t + nx * (r_up + h), z + nz * (r_up + h))
    return f'''
<body name="{name}_d" pos="{a[0]:.6f} 0 {a[1]:.6f}"><joint name="{name}_d" type="hinge" axis="0 1 0" armature="2e-6" damping="1e-6"/>
  <geom class="roller" type="cylinder" size="{r_low} 0.008" zaxis="0 1 0" mass="0.006"/></body>
<body name="{name}_i" pos="{b[0]:.6f} 0 {b[1]:.6f}"><joint name="{name}_s" type="slide" axis="{nx:.6f} 0 {nz:.6f}" range="-0.0002 0.003" limited="true" solreflimit="0.0006 1" solimplimit="0.98 0.995 0.0001" stiffness="150" springref="{-p.preload/150:.6f}" damping="0.6"/>
  <joint name="{name}_i" type="hinge" axis="0 1 0" armature="1e-6" damping="1e-6"/>
  <geom class="roller" type="cylinder" size="{r_up} 0.008" zaxis="0 1 0" mass="0.006"/></body>'''


LIP_L, LIP_RI, LIP_RO = 0.34, 0.350, 0.7245      # depth of the corral, polar radii of its side lips
BLADE_T, BLADE_R = 0.118, 0.520


def lip(name, R, n=7):
    """Side lip that follows the arc of the sweep, from the blade end forward."""
    a0, a1 = math.asin(BLADE_T / R), math.asin(min(0.98, (BLADE_T + LIP_L) / R)) if R > 0.5 else math.asin(BLADE_T / R) + LIP_L / 0.53
    out = ''
    for k in range(n):
        u, v = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        p, q = (R * math.sin(u), R * math.cos(u)), (R * math.sin(v), R * math.cos(v))
        L = math.dist(p, q)
        out += (f'<geom name="{name}{k}" class="blade" type="box" size="{L/2+.0005:.5f} 0.0015 0.0125" pos="{(p[0]+q[0])/2-BLADE_T:.5f} {(p[1]+q[1])/2-BLADE_R:.5f} 0.0125" '
                f'euler="0 0 {math.atan2(q[1]-p[1], q[0]-p[0]):.5f}" mass="0.01"/>')
    return out


def build(p: P, n_cards=19, spare=False, finger=False):
    shelf = [(1.6 + 0.12 * (i % 5), -0.4 + 0.12 * (i // 5), 0.02) for i in range(n_cards)]
    L = p.l_beam
    j_mode = (p.m_head + p.m_carriage + p.m_shoe) * 0.62 ** 2 + p.m_beam * L ** 2 / 3 + p.m_blade * 0.52 ** 2
    n = P()          # stiffness belongs to the beam: extra payload lowers the frequency
    j_nom = (n.m_head + n.m_carriage + n.m_shoe) * 0.62 ** 2 + n.m_beam * L ** 2 / 3 + n.m_blade * 0.52 ** 2
    K = j_nom * (2 * math.pi * p.f_arm) ** 2
    C = 2 * p.z_arm * j_nom * 2 * math.pi * p.f_arm
    nt, nz = p.nip
    a = math.pi / 2 - p.exit_a
    sl = p.slot_deg * DEG
    # felt: one half plane ending at the slot line, and a strip behind the slot
    def felt_box(name, edge, sign, width):
        off = 0.118 # slot line is parallel to the blade when the arm points at slot_deg
        # local frame: x along +t, y along r at azimuth slot_deg
        c = rot2(-sl, (edge + sign * width / 2, 0.0))
        return f'<geom name="{name}" class="felt" type="box" size="{width/2} 1.3 0.01" pos="{c[0]:.6f} {c[1]:.6f} -0.01" euler="0 0 {-sl:.6f}"/>'
    slot0 = 0.118
    xml = f'''<mujoco model="orbit01">
<compiler angle="radian" autolimits="true"/>
<option timestep="{p.dt}" integrator="implicitfast" density="1.2" viscosity="1.8e-5" cone="elliptic" impratio="3" iterations="30" ls_iterations="20"><flag sleep="enable"/></option>
<size memory="400M"/>
<default>
 <geom solref="{p.card_sol} 1" solimp="0.97 0.995 0.0001"/>
 <default class="card"><geom type="box" contype="1" conaffinity="1" friction="{p.mu_cc} 0.0005 0.00001" condim="3"/></default>
 <default class="felt"><geom solref="0.004 1.6" contype="2" conaffinity="1" friction="{p.mu_felt} 0.0005 0.00001" priority="1"/></default>
 <default class="throat"><geom type="box" contype="4" conaffinity="1" friction="{p.mu_guide} 0 0" priority="1" mass="0.004"/></default>
 <default class="rear"><geom type="box" contype="4" conaffinity="1" friction="{p.mu_guide} 0 0" priority="1" mass="0.002"/></default>
 <default class="front"><geom type="box" contype="4" conaffinity="1" friction="{p.mu_guide} 0 0" priority="1" mass="0.002"/></default>
 <default class="roller"><geom contype="4" conaffinity="1" friction="{p.mu_roller} 0 0" priority="2" solref="0.0015 1"/></default>
 <default class="blade"><geom contype="4" conaffinity="1" friction="{p.mu_blade} 0 0" priority="1"/></default>
 <default class="mass"><geom contype="0" conaffinity="0"/></default>
</default>
<worldbody>
 {felt_box('felt', slot0, -1, 2.6)}
 {felt_box('felt2', slot0 + 0.135, 1, 0.35)}
 <geom name="binwall" class="felt" type="box" size="0.0015 0.235 0.07" pos="{rot2(-sl,(slot0-0.0025,0.567))[0]:.5f} {rot2(-sl,(slot0-0.0025,0.567))[1]:.5f} -0.092" euler="0 0 {-sl:.6f}"/>
 <geom name="chute" class="felt" type="box" size="0.10 0.30 0.005" pos="{rot2(-sl,(slot0+0.07,0.52))[0]:.5f} {rot2(-sl,(slot0+0.07,0.52))[1]:.5f} -0.165" euler="0 0 {-sl:.6f}"/>
 <geom name="chuteback" class="felt" type="box" size="0.003 0.17 0.09" pos="{rot2(-sl,(slot0+0.135,0.52))[0]:.5f} {rot2(-sl,(slot0+0.135,0.52))[1]:.5f} -0.075" euler="0 0 {-sl:.6f}"/>
 <geom name="chuteout" class="felt" type="box" size="0.07 0.003 0.09" pos="{rot2(-sl,(slot0+0.07,0.79))[0]:.5f} {rot2(-sl,(slot0+0.07,0.79))[1]:.5f} -0.08" euler="0 0 {-sl:.6f}"/>
 <geom name="shelf" type="plane" size="0 0 1" pos="0 0 -0.25" contype="2" conaffinity="1"/>
 <body name="rotor"><joint name="phi" type="hinge" axis="0 0 -1" armature="{p.j_rotor+p.j_hub}" damping="0.15"/>
  <geom class="mass" type="cylinder" size="0.02 0.02" pos="0 0 0.16" mass="0.5"/>
  <body name="beam"><joint name="flex" type="hinge" axis="0 0 -1" stiffness="{K:.1f}" damping="{C:.3f}"/>
   <geom class="mass" type="box" size="0.03 {L/2} 0.03" pos="0 {L/2} 0.19" mass="{p.m_beam}"/>
   <body name="blade" pos="0.118 0.52 0" gravcomp="1"><joint name="blade" type="slide" axis="0 0 1" range="{p.blade_gap} 0.05" solreflimit="0.001 1" solimplimit="0.98 0.999 0.0001" damping="6"/>
     <geom name="blade" class="blade" type="box" size="0.0015 0.190 0.0125" pos="0 0 0.0125" mass="{p.m_blade}"/>
     {lip('lip_o', LIP_RO)}
     {lip('lip_i', LIP_RI)}</body>
   <body name="carriage"><joint name="r" type="slide" axis="0 1 0" range="0.2 0.78" damping="4"/>
     <geom class="mass" type="box" size="0.05 0.05 0.015" pos="0 0 0.18" mass="{p.m_carriage}"/>
   <body name="head" pos="0 0 0"><joint name="psi" type="hinge" axis="0 0 -1" range="-1.2 1.2" armature="0.004" damping="0.05"/>
     <geom class="mass" type="box" size="0.05 0.05 0.04" pos="0 0 0.11" mass="{p.m_head}"/>
     {guides(p)}
     {nip_xml(p,'tn',p.t_throat,p.z_nip0,math.pi,R_ROLL,R_ROLL)}
     {nip_xml(p,'rn',p.t_throat+nt,nz,math.pi-a,R_ROLL,R_LOW)}
     {nip_xml(p,'fn',p.t_throat-nt,nz,a,R_ROLL,R_LOW)}
     {'<body name="finger" pos="-0.105 0 0"><joint name="finger" type="slide" axis="0 0 1" range="-0.003 0.05" damping="1"/><geom name="finger" class="roller" friction="0.9 0.002 0" type="sphere" size="0.006" pos="0 -0.022 0.006" mass="0.01"/><geom name="finger2" class="roller" friction="0.9 0.002 0" type="sphere" size="0.006" pos="0 0.022 0.006" mass="0.01"/></body>' if finger else ''}
   </body></body>
  </body>
 </body>
 <body name="shoe"><freejoint name="shoe"/><geom class="mass" type="box" size="0.065 0.048 0.034" mass="{p.m_shoe}"/></body>
 {'<body name="shoe2"><freejoint name="shoe2"/><geom class="mass" type="box" size="0.065 0.048 0.034" mass="'+str(p.m_shoe)+'"/></body>' if spare else ''}
 <body name="paddle" pos="0 {p.dealer_r} 0.00005"><joint name="paddle" type="hinge" axis="0 1 0" range="-0.02 3.2" damping="0.002" armature="1e-4"/>
   <geom name="paddle" contype="8" conaffinity="1" friction="0.5 0.001 0" priority="1" type="box" size="0.0315 0.042 0.001" pos="-0.0365 0 -0.001" mass="0.02"/></body>
 {''.join(card_xml(p, i, shelf[i]) for i in range(n_cards))}
</worldbody>
<equality>
 <weld name="shoe" body1="head" body2="shoe" relpose="{SHOE_T} 0 {SHOE_Z} 1 0 0 0" solref="0.004 1"/>
 {'<weld name="shoe2" body1="head" body2="shoe2" relpose="'+f'{SHOE_T} 0 {SHOE_Z}'+' 1 0 0 0" solref="0.004 1" active="false"/>' if spare else ''}
</equality>
<actuator>
 <motor name="phi" joint="phi" ctrlrange="{-p.tau_max} {p.tau_max}"/>
 <motor name="r" joint="r" ctrlrange="{-p.f_max} {p.f_max}"/>
 <motor name="psi" joint="psi" ctrlrange="{-p.psi_max} {p.psi_max}"/>
 <position name="blade" joint="blade" kp="700" forcerange="-9 30"/>
 <position name="paddle" joint="paddle" kp="6" kv="0.12" forcerange="-1.2 1.2"/>
 <adhesion name="vac" body="paddle" ctrlrange="0 1" gain="3.0"/>
 <velocity name="tn" joint="tn_d" kv="0.004" forcerange="-0.06 0.06"/>
 <velocity name="tnu" joint="tn_i" kv="0.004" forcerange="-0.06 0.06"/>
 <velocity name="rn" joint="rn_d" kv="0.004" forcerange="-0.06 0.06"/>
 <velocity name="rnu" joint="rn_i" kv="0.004" forcerange="-0.06 0.06"/>
 <velocity name="fn" joint="fn_d" kv="0.004" forcerange="-0.06 0.06"/>
 <velocity name="fnu" joint="fn_i" kv="0.004" forcerange="-0.06 0.06"/>
 {'<position name="finger" joint="finger" kp="400" kv="4" forcerange="'+str(-p.press)+' 5"/>' if finger else ''}
</actuator></mujoco>'''
    m = mujoco.MjModel.from_xml_string(xml)
    return m
