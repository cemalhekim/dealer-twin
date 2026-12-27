"""python3 build.py : packs all viewers into one HTML file (gzip + base64, each opened on demand).
All viewer inputs are local to the checkout."""
import base64, gzip, json, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def load(src):
    with open('../' + src, 'rb') as f: return f.read()
D = json.load(open('designs.json')); R = json.load(open('../out/rec_round.json')); m = R['metrics']; iv = []; prev = R['t_start']
for l in R['lays']: iv.append(l['rest'] - (l['req'] if l['kind'] != 'initial' else prev)); prev = l['rest']
H = next(d for d in D if d["id"] == "hibrit"); H.update(slow=round(max(iv)*1e3), d16=m['deal16'], clean=m['clear'], shoe=f"{json.load(open('../out/rec_shoe.json'))['metrics']['total']:.2f} s".replace('.', ','))
B = ''
for d in D:
    raw = load(d.pop('src')); B += f'<script type="text/plain" id="v-{d["id"]}">{base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode()}</script>\n'
    p = f'thumb/{d["id"]}.jpg'; d['img'] = 'data:image/jpeg;base64,' + base64.b64encode(open(p, 'rb').read()).decode() if os.path.exists(p) else ''
h = open('index.html', encoding='utf8').read().replace('/*META*/', json.dumps(D, ensure_ascii=False).replace('<', '\\u003c')).replace('/*BLOBS*/', B)
open('ROBOT-KRUPIYE.html', 'w', encoding='utf8').write(h); print(round(len(h)/1e6, 2), 'MB', H['slow'], H['d16'], H['clean'], H['shoe'])
