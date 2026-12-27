"""Fills report.md.in with the measured numbers and writes rapor.md."""
import json, os
from .summary import good, tr

r = json.load(open('out/results.json')); R = json.load(open('out/rec_round.json')); F = json.load(open('out/rec_full.json')); m = R['metrics']
al = r['robust']['cases'] + r['robust']['random']; c = dict(r['robust']['cases']); bad = [(n, v) for n, v in al if not good(v)]
iv = [R['lays'][0]['rest'] - R['t_start'], *m['gaps_rest'], *m['demand']]
why = lambda v: v.get('error') or ', '.join(filter(None, [f"{v['left']} kart masada kaldı" if v['left'] else '', f"sapma {tr(v['err'], 0)} mm" if v['err'] >= 10 else '', f"en yavaş kart {max(v['gap'], v['demand']) * 1e3:.0f} ms" if max(v['gap'], v['demand']) >= .65 else '',
                                                               'kapalı kart göründü' if v['hole_seen'] else '', 'masadaki karta değdi' if v['touched'] else '']))
fail = 'Kart sertliği, sürtünme, merdane aşınması, kol esnekliği ve ağırlık hesabı değiştirildi. Sağlamayanlar tasarımın sınırlarını gösterir: ana motorun yaklaşık 105 N·m vermesi ve süpürge dudağının keçeye değmesi şart.\n\n' + '\n'.join(f'- {n}: {why(v)}.' for n, v in bad) if bad else ''
h = c.get('Kol 4 kg daha ağır')
heavy = f" Kol varsayılandan 4 kg ağır çıkarsa tepe tork {tr(h['tau'], 0)} N·m olur{' ve şartlar yine sağlanır' if good(h) else ''}." if h else ''
half = c['Kol ivmesi %50']
li = lambda a: '\n'.join('- ' + x for x in a)
s = open(os.path.join(os.path.dirname(__file__), 'report.md.in')).read().format(
    worst=round(max(iv) * 1e3), shoe=tr(r['extras']['shoe']['total']), clear=tr(m['clear']), full=tr(F['metrics']['time']), deal16=tr(m['deal16']), reveal=tr(m['reveal']), split=tr(r['extras']['split']['separate']),
    err=tr(max(m['err']), 1), ok=len(al) - len(bad), tot=len(al), fail=fail, bare=m['hole_seen_bare'], pace=r['pace']['text'], sing=r['singulate']['text'], tau=tr(m['tau_max'], 0), rms=tr(m['tau_rms'], 0), heavy=heavy, vtip=tr(m['v_tip'], 1),
    half=round(max(half['gap'], half['demand']) * 1e3), limits=li(r['limits']), next=li(r['next']))
open('rapor.md', 'w').write(s); print(fail)
