"""The full round repeated under changed conditions. Every row is one uninterrupted physics run."""
import json, sys
import numpy as np
from multiprocessing import Pool
from .params import P
from .round import run

CASES = {
 'Temel': ({}, {}),
 'Yarım zaman adımı': (dict(dt=.0001), {}),
 'Robot torku ve ivmesi %80': (dict(acc_scale=.8), {}),
 'Robot torku ve ivmesi %60': (dict(acc_scale=.6), {}),
 'Robot torku ve ivmesi %50': (dict(acc_scale=.5), {}),
 'Robot torku ve ivmesi %40': (dict(acc_scale=.4), {}),
 'Tambur ekseni (J4) ivmesi yarıya iner': (dict(acc4=160.), {}),
 'Kol esnekliği 20 Hz, kontrolcü 30 Hz sanıyor': (dict(f_flex=20.), {}),
 'Kol esnekliği telafisi kapalı': ({}, dict(comp=0.)),
 'Kütle hesabı %15 hatalı': ({}, dict(j_err=.85)),
 'Tambur 1 kg ağır, kontrolcü bilmiyor': (dict(m_extra=1.0), {}),
 'Keçe 0,5 mm yüksek': (dict(felt_dz=.0005), {}),
 'Keçe 0,5 mm alçak': (dict(felt_dz=-.0005), {}),
 'Keçe 1,0 mm alçak': (dict(felt_dz=-.0010), {}),
 'Vakum 10 ms geç bırakır': (dict(lag_off=.010), {}),
 'Vakum 20 ms geç bırakır': (dict(lag_off=.020), {}),
 'Vakum 35 ms geç bırakır': (dict(lag_off=.035), {}),
 'Vakum kuvveti yarıya iner': (dict(vac=2.0), {}),
 'Kıvrık kartlar, yaklaşık 0,8 mm': (dict(warp=.10), {}),
 'Ters kıvrık kartlar, yaklaşık 0,8 mm': (dict(warp=-.10), {}),
 'Yumuşak kart, E = 1,5 GPa': (dict(card_E=1.5e9), {}),
 'Sert kart, E = 6,0 GPa': (dict(card_E=6.0e9), {}),
 'Kaygan keçe, μ = 0,30': (dict(mu_felt=.30), {}),
 'Pürüzlü keçe, μ = 0,75': (dict(mu_felt=.75), {}),
 'Kart–kart μ = 0,45': (dict(mu_cc=.45), {}),
}


def random_case(k):
    g = np.random.default_rng(2000 + k); u = lambda a, b: float(g.uniform(a, b))
    return (dict(card_E=u(1.5e9, 6e9), mu_felt=u(.32, .7), mu_cc=u(.18, .45), mu_guide=u(.12, .3), mu_pad=u(.45, .9), vac=u(2.5, 5.), f_flex=u(22, 40), m_extra=u(-.2, .6), felt_dz=u(-.0005, .0005),
                 warp=u(-.1, .1), lag_off=u(0, .010), card_m=u(.0017, .0019), lip=u(-.0004, .0001), acc_scale=u(.75, 1.0)), dict(j_err=u(.92, 1.08)))


def good(v): return bool(not v.get('error') and max(v['gaps']) < .65 and max(v['demand']) < .65 and v['clear'] and v['clear'] < 5 and not v['left'] and max(v['err']) < 6 and v['faces'] and not v['touched'] and not v['seen'])


def job(a):
    name, (kw, ck) = a
    try: m = run(P().with_(**kw), verbose=False, react=.3, **ck)[2]
    except Exception as e: m = dict(error=repr(e)[:160])
    m['ok'] = good(m); return name, dict(m, kw=dict(kw, **ck))


if __name__ == '__main__':
    which, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    jobs = (list(CASES.items()) if which == 'cases' else [(f'Rastgele {k+1}', random_case(k)) for k in range(hi)])[lo:hi]
    out = []
    with Pool(int(sys.argv[4])) as po:
        for r in po.imap(job, jobs, chunksize=1):
            out.append(r); n, x = r
            print(n, 'OK' if x['ok'] else 'FAIL', x.get('error') or dict(gap=round(max(x['gaps'])*1e3), d16=round(x['deal16'], 2), dem=round(max(x['demand'])*1e3), clear=x['clear'] and round(x['clear'], 2), left=x['left'], err=round(max(x['err']), 1), touched=x['touched'], seen=x['seen'], faces=x['faces']), flush=True)
            json.dump(out, open(f'out/robust_{which}_{lo}.json', 'w'), ensure_ascii=False)
