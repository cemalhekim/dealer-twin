"""python3 -m hibrit.robust : whole rounds under changed conditions."""
import json, traceback
from multiprocessing import Pool
import numpy as np
from . import cell as H, path as hp
from orbit.robust import random_case
B = dict(hp.CFG); ST = hp.STOP
C = [('Temel', {}, {}, {}), ('Yumuşak kart, E = 1,5 GPa', dict(card_E=1.5e9), {}, {}), ('Sert kart, E = 4,5 GPa', dict(card_E=4.5e9), {}, {}), ('Çok sert kart, E = 6,6 GPa', dict(card_E=6.6e9), {}, {}),
 ('Çok sert kart, serme hızı 1,0 m/s', dict(card_E=6.6e9, v_lay=1.), {}, {}), ('Serme hızı 1,0 m/s', dict(v_lay=1.), {}, {}), ('Kaygan keçe, μ = 0,30', dict(mu_felt=.3), {}, {}), ('Pürüzlü keçe, μ = 0,75', dict(mu_felt=.75), {}, {}),
 ('Kart–kart μ = 0,45', dict(mu_cc=.45), {}, {}), ('Aşınmış merdane, μ = 0,55', dict(mu_roller=.55), {}, {}), ('Kanal sürtünmesi μ = 0,30', dict(mu_guide=.3), {}, {}), ('Kol esnekliği 20 Hz', dict(f_arm=20.), {}, {}),
 ('Robot ivmesi %70', {}, dict(scale=.7), {}), ('Robot ivmesi %50', {}, dict(scale=.5), {}), ('Başlık 1 kg ağır', {}, dict(mtool=3.9), {}), ('Düz çizgi ivmesi 10 m/s²', {}, dict(stop=10.), {}),
 ('Halka ile keçe arasında 0,15 mm boşluk', dict(blade_gap=.00015), {}, {}), ('Kenar sensörü kapalı', dict(sync=False), {}, {}), ('Daha ucuz robot: Epson LS10-B', {}, dict(robot='LS10-B'), {})]
def rnd_case(k): kw, ck = random_case(k); return f'Rastgele {k+1}', kw, {}, ck
def job(a):
    n, kw, cf, ck = a; cf = dict(cf); hp.STOP = cf.pop('stop', ST); hp.CFG.update({**B, **cf}); hp.STAT.clear()
    try:
        c, pl, m, _ = H.rnd.run(H.P(**kw), verbose=False, **ck)
        return n, dict(gap=max(max(m['gaps_rest']), m['first']), demand=max(m['demand']), err=max(m['err']), clear=m['clear'], left=m['left'], deal16=m['deal16'], face_ok=pl['faces_ok'], touched=m['touched'], hole_seen=m['hole_seen'])
    except Exception: return n, dict(error=traceback.format_exc()[-300:])
if __name__ == '__main__':
    J = C + [rnd_case(k) for k in range(12)]
    with Pool(4) as po: R = []; [(R.append(r), print(*r, flush=True), json.dump(R, open('out/robust.json', 'w'), ensure_ascii=False)) for r in po.imap(job, J)]
