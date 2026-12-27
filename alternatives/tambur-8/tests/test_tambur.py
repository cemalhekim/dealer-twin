"""Quick checks (about a minute). The long robustness set lives in tambur.robust."""
import json, math, os
import numpy as np
import pytest
from tambur.params import P, DEG, NP, slot_pose
from tambur.robot import Path, limits, torque, tcp_acc, ik, fk
from tambur.plan import Plan
from tambur.round import plan, prepare, exposed, START

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')


def test_inverse_kinematics():
    p = P(); x, y = fk(p, *ik(p, .3, .35)); assert abs(x - .3) < 1e-9 and abs(y - .35) < 1e-9


@pytest.mark.parametrize('r', [.40, .475, .55])
def test_planner_is_not_faster_than_the_catalogue(r):
    """300 mm with 2 kg takes 0.30 s there and back with the lifts. One way must not take less than half of that."""
    p = P(m_drum=2.0); assert Path(p, -.15, r - .25, 0.).goto(.15, r - .25) >= .149


def test_reference_respects_the_robot_limits():
    p = P(); pl = plan(p, .3); r = pl.path.array(); t1, t2 = pl.path.torques(); L = limits(p)
    assert abs(t1).max() <= 1.03 * L[0] and abs(t2).max() <= 1.03 * L[1]
    q4 = r[:, 2] - r[:, 0] - r[:, 1]; q4v = r[:, 6] - r[:, 4] - r[:, 5]
    assert abs(r[:, 4]).max() <= p.q1d and abs(r[:, 5]).max() <= p.q2d and abs(q4v).max() <= p.q4d
    assert max(abs(q4.min()), abs(q4.max())) < 510 * DEG
    x, y = fk(p, r[:, 0], r[:, 1]); R = np.hypot(x - p.base[0], y - p.base[1]); assert R.max() < .80 and R.min() > .178


def test_every_transfer_with_a_full_drum():
    """Any seat to any other seat, with one pad step in between."""
    p = P(); worst = 0
    for a in range(8):
        for b in range(8):
            if a == b: continue
            pl = Plan(p, START, yaw=-210 * DEG); pl.path.wait(.1); pl.place(a, 0); pl.place(b, 0); l = pl.lays; worst = max(worst, l[1]['tr'] - l[0]['tr'])
    assert worst < .45


def test_visibility_check_finds_the_cards_without_the_cover():
    """Control for the 'never seen' result: without drum, table and lid the same check does see a card face."""
    p = P(); pl = plan(p); c = prepare(p, pl, 24); i = pl.start[0][0]
    assert not exposed(c, i) and exposed(_lift(c, i), i, cover=False)


def _lift(c, i):
    c.put(i, .1, .5, .3, .4, up=True); import mujoco; mujoco.mj_forward(c.m, c.d); return c


def test_cassette_stays_below_the_table_while_turning():
    p = P(); a = np.linspace(0, math.pi, 181); z = p.ld_z + p.card_t/2 + .0015 - p.cas_dip*np.sin(a)**2 + .0345*np.sin(a) + .0031*abs(np.cos(a)); assert z.max() < -.002


need = lambda f: pytest.mark.skipif(not os.path.exists(f'{OUT}/{f}'), reason=f'{f} is missing')


@need('rec_round.json')
def test_recorded_round_meets_the_brief():
    r = json.load(open(f'{OUT}/rec_round.json')); m = r['metrics']; assert len(r['lays']) == 19
    assert max(m['gaps'] + [m['first']] + m['demand']) < .65 and m['clear'] < 5 and m['left'] == 0
    assert m['faces'] and not m['touched'] and not m['seen'] and max(m['err']) < 6
    assert max(m['tau1'], m['tau2']) < 1.03 and max(m['v1'], m['v2'], m['v4']) < 1


@need('rec_shoe.json')
def test_recorded_shoe_change():
    m = json.load(open(f'{OUT}/rec_shoe.json'))['metrics']; assert m['total'] < 30 and m['old_left'] == 0 and m['hole_down'] and m['others_up'] and m['drum_ok'] and m['nests_ok']
