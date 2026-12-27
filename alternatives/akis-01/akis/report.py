"""Fills docs/rapor.taslak.md with the measured values -> dist/rapor.md"""
import json, os, sys
J = lambda n: json.load(open(f'out/{n}.json')); tr = lambda x, d=2: f'{x:.{d}f}'.replace('.', ',')
R, S, F, H, X = J('rec_round'), J('rec_split'), J('rec_full'), J('rec_shoe'), J('results'); m = R['metrics']; A = X['robust']['cases'] + X['robust']['random']
li = lambda a: '\n'.join('- ' + x for x in a)
t = open('docs/rapor.taslak.md').read()
for k, v in dict(worst=str(round(max(m['worst_gap'], m['worst_demand']) * 1e3)), shoe=tr(H['metrics']['total']), c19=tr(m['box']), c33=tr(F['metrics']['box']), d16=tr(m['deal16']), ok=str(sum(bool(r[1]['ok']) for r in A)), n=str(len(A)), fail=X['failtext'],
                 err=tr(max(m['err_x'], m['err_y']), 1), split=' ve '.join(tr(x) for x in S['metrics']['split']), pace=X['pace']['text'], sing=X['singulate']['text'], shoetext=X['shoetext'], unit=sys.argv[1], limits=li(X['limits']), next=li(X['next'])).items(): t = t.replace('{' + k + '}', v)
os.makedirs('dist', exist_ok=True); open('dist/rapor.md', 'w').write(t); assert '{' not in t.replace('`', ''), t[t.index('{'):][:60]
