"""Full round repeated under changed conditions. Every row is one uninterrupted physics run."""
import json, sys
import numpy as np
from multiprocessing import Pool
from .params import P
from .round import run

CASES = {
 'Temel': ({}, {}),
 'Yarım zaman adımı': (dict(dt=.0001, card_sol=.0004), {}),
 'Yumuşak kart, E = 1,5 GPa': (dict(card_E=1.5e9), {}),
 'Sert kart, E = 4,5 GPa': (dict(card_E=4.5e9), {}),
 'Çok sert kart, E = 6,6 GPa': (dict(card_E=6.6e9), {}),
 'Kaygan keçe, μ = 0,30': (dict(mu_felt=.30), {}),
 'Pürüzlü keçe, μ = 0,75': (dict(mu_felt=.75), {}),
 'Kart–kart μ = 0,15': (dict(mu_cc=.15), {}),
 'Kart–kart μ = 0,45': (dict(mu_cc=.45), {}),
 'Kanal sürtünmesi μ = 0,30': (dict(mu_guide=.30), {}),
 'Aşınmış merdane, μ = 0,55': (dict(mu_roller=.55), {}),
 'Yay kuvveti %60': (dict(preload=7.2), {}),
 'Kol esnekliği 20 Hz': (dict(f_arm=20.), {}),
 'Kütle hesabı %15 hatalı': ({}, dict(j_err=.85)),
 'Başlık 0,8 kg ağır, kontrolcü bilmiyor': (dict(m_head=1.75), dict(j_err=.80)),
 'Kol 4 kg daha ağır': (dict(m_beam=7.2, tau_max=175.), {}),
 'Süpürge keçeye yalnızca değiyor': (dict(blade_gap=0.), {}),
 'Süpürge ile keçe arasında 0,15 mm boşluk': (dict(blade_gap=.00015), {}),
 'Kenar sensörü kapalı': (dict(sync=False), {}),
 'Tork sınırı 80 N·m, ivme %70': (dict(tau_max=80., acc_phi=36.), {}),
 'Kol ivmesi %50': (dict(acc_phi=26., acc_r=15.), {}),
 'Kart bırakma hızı 1,2 m/s': (dict(v_lay=1.2), {}),
}


def random_case(k):
    g = np.random.default_rng(1000 + k)
    u = lambda a, b: float(g.uniform(a, b))
    return (dict(card_E=u(1.5e9, 6.6e9), mu_felt=u(.35, .65), mu_cc=u(.18, .42), mu_guide=u(.12, .28), mu_roller=u(.65, 1.0), preload=u(9.5, 13),
                 f_arm=u(24, 40), m_head=u(.85, 1.25), card_m=u(.0017, .0019), card_t=u(.00028, .00031)), dict(j_err=u(.92, 1.08), enc_noise=5e-6, seed=k))


def job(a):
    name, (kw, ck) = a
    try:
        c, pl, m, tr = run(P().with_(**kw), verbose=False, **ck)
        L = pl['lays']
        return name, dict(gap=max(m['gaps_rest']), gap_rel=max(m['gaps_release']), deal16=m['deal16'], demand=max(m['demand']), clear=m['clear'], left=m['left'],
                          err=max(m['err']), yaw=max(map(abs, m['yaw'])), tau=m['tau_max'], v_tip=m['v_tip'], rms=m['tau_rms'], reveal=m['reveal'],
                          first=m['first'], touched=m['touched'], hole_seen=m['hole_seen'], hole_seen_bare=m['hole_seen_bare'], T=m['T'], face_ok=pl['faces_ok'], kw=kw)
    except Exception as e:
        return name, dict(error=repr(e)[:120], kw=kw)


if __name__ == '__main__':
    which = sys.argv[1]
    jobs = list(CASES.items()) if which == 'cases' else [(f'Rastgele {k+1}', random_case(k)) for k in range(int(sys.argv[2]))]
    out = []
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 3) as po:
        for r in po.imap(job, jobs):
            out.append(r); n, x = r
            print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items() if k != 'kw'}, flush=True)
            json.dump(out, open(f'out/robust_{which}.json', 'w'), ensure_ascii=False, indent=1)
