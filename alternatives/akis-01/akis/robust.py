"""Full round repeated under changed conditions. Every row is one uninterrupted physics run."""
import json, sys
import numpy as np
from multiprocessing import Pool
from .params import P
from .round import run

CASES = {
 'Temel': ({}, {}),
 'Yarım zaman adımı': (dict(dt=.0001), {}),
 'Yumuşak kart, E = 1,5 GPa': (dict(card_E=1.5e9), {}),
 'Sert kart, E = 4,5 GPa': (dict(card_E=4.5e9), {}),
 'Çok sert kart, E = 6,6 GPa': (dict(card_E=6.6e9), {}),
 'Kaygan bant, μ = 0,30': (dict(mu_felt=.30), {}),
 'Pürüzlü bant, μ = 0,75': (dict(mu_felt=.75), {}),
 'Kart–kart μ = 0,15': (dict(mu_cc=.15), {}),
 'Kart–kart μ = 0,20': (dict(mu_cc=.20), {}),
 'Kart–kart μ = 0,45': (dict(mu_cc=.45), {}),
 'Kanal sürtünmesi μ = 0,30': (dict(mu_guide=.30), {}),
 'Aşınmış merdane, μ = 0,55': (dict(mu_roller=.55), {}),
 'Merdane çapı %3 küçülmüş': (dict(wheel_scale=.97), {}),
 'Merdane baskısı %60': (dict(N_wheel=1.5, preload=4.8), {}),
 'Kanal aralığı %30 dar': (dict(gap=.0007), {}),
 'Kart kalınlığı 0,33 mm': (dict(card_t=.00033), {}),
 'Kenar sensörü 0,5 mm gürültülü': ({}, dict(noise=.0005)),
 'Kenar sensörü kapalı': (dict(sensors=False), {}),
 'Yönlendirici klape 20 ms': (dict(t_gate=.020), {}),
 'Motor ivmesi %60': (dict(acc_motor=90., acc=45.), {}),
 'Hız ve ivme %70': (dict(v_line=2.7, v_ramp=2.3, v_loop=1.8, acc=52.), {}),
}
for k in (1, 2, 3): CASES[f'33 kart, sensör gürültülü, {k}'] = ({}, dict(name='full', seed=k, noise=.0002))
for k in (1, 2): CASES[f'İki split, sensör gürültülü, {k}'] = ({}, dict(name='split', seed=k, noise=.0002))


def random_case(k):
    g = np.random.default_rng(2000 + k); u = lambda a, b: float(g.uniform(a, b))
    return (dict(card_E=u(1.5e9, 6.0e9), mu_felt=u(.35, .65), mu_cc=u(.18, .42), mu_guide=u(.12, .28), mu_roller=u(.65, 1.0), preload=u(6, 10), N_wheel=u(1.9, 3.1),
                 card_m=u(.0017, .0019), card_t=u(.00028, .00032), wheel_scale=u(.985, 1.015)), dict(noise=.0002, seed=k))


def job(a):
    name, (kw, ck) = a
    try:
        s, g, m, _ = run(P().with_(**kw), **ck)
        return name, dict(gap=m['worst_gap'], deal16=m['deal16'], demand=m['worst_demand'], reveal=m['reveal'], clear=m['box'], left=len(m['left']), order=m['order_ok'],
                          err=max(m['err_x'], m['err_y']), yaw=m['yaw'], hole_seen=m['hole_seen'], face_ok=m['faces'], ok=m['ok'], kw={**kw, **ck})
    except Exception as e:
        return name, dict(error=repr(e)[:120], ok=False, kw=kw)


if __name__ == '__main__':
    which = sys.argv[1]; jobs = list(CASES.items()) if which == 'cases' else [(f'Rastgele {k+1}', random_case(k)) for k in range(int(sys.argv[2]))]
    fn = f'out/robust_{which}.json'; out = json.load(open(fn)) if 'resume' in sys.argv else []      # 'resume': goes on after a stop
    have = {n for n, _ in out}; jobs = [j for j in jobs if j[0] not in have]
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4) as po:
        for r in po.imap(job, jobs):
            out.append(r); n, x = r; print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items() if k != 'kw'}, flush=True)
            json.dump(out, open(f'out/robust_{which}.json', 'w'), ensure_ascii=False, indent=1)
