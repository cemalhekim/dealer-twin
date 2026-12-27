"""python3 build.py : packs all viewers into one HTML file (gzip + base64, each opened on demand).
A source written as branch:path in designs.json is read from that branch of origin (git fetch origin first)."""
import base64, gzip, json, os, subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def load(src):
    return subprocess.run(['git', 'show', 'origin/' + src], check=True, capture_output=True).stdout if ':' in src else open('../' + src, 'rb').read()
D = json.load(open('designs.json')); R = json.load(open('../out/rec_round.json')); m = R['metrics']; iv = []; prev = R['t_start']
for l in R['lays']: iv.append(l['rest'] - (l['req'] if l['kind'] != 'initial' else prev)); prev = l['rest']
D[0].update(slow=round(max(iv)*1e3), d16=m['deal16'], clean=m['clear'], shoe=f"{json.load(open('../out/rec_shoe.json'))['metrics']['total']:.2f} s".replace('.', ','))
B = ''
for d in D:
    raw = load(d.pop('src')); B += f'<script type="text/plain" id="v-{d["id"]}">{base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode()}</script>\n'
    p = f'thumb/{d["id"]}.jpg'; d['img'] = 'data:image/jpeg;base64,' + base64.b64encode(open(p, 'rb').read()).decode() if os.path.exists(p) else ''
h = open('index.html', encoding='utf8').read().replace('/*META*/', json.dumps(D, ensure_ascii=False).replace('<', '\\u003c')).replace('/*BLOBS*/', B)
open('ROBOT-KRUPIYE.html', 'w', encoding='utf8').write(h); print(round(len(h)/1e6, 2), 'MB', D[0]['slow'], D[0]['d16'], D[0]['clean'], D[0]['shoe'])
