"""Contact-simulation poses for the 'gather' picture: new card fan, final cleanup motion. Usage: sweep_frame.py <repo> base 0 (env OUT)"""
import os
src = open('sc_feeder.py').read().split("bx, by = sc.BIN")[0]; exec(src)
deck = [('c%02d' % (s+1), 'c%02d' % (s+9), {1: 'c17', 2: 'c18'}.get(s)) for s in range(7)]
order = [c for t in deck for c in t if c] + ['c08', 'c16', 'c19']; assert len(order) == n
fr = [f for f in r['frames'] if marks['arc'][0] < f['t'] < marks['arc'][1]]
out = []
for f in fr:
    d = {k: f['b'][i] for i, k in enumerate(rs.TRACKED)}; off = len(f['b']) - n
    d.update({o: f['b'][off+i] for i, o in enumerate(order)}); out.append(dict(t=f['t']-marks['arc'][0], b={k: [float(x) for x in v] for k, v in d.items()}))
json.dump(out, open(os.environ['OUT'], 'w'))
for f in out[::3]: print(round(f['t'], 2), [round(x, 3) for x in f['b']['tool'][:3]])
