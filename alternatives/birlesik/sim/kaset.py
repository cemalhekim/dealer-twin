"""ASTRA 04-S cassette contact test, now for every card: the cassette also starts upside down (spring leaf below).
Every second card is turned from that side, so both starts must pass."""
import sys, json, inspect, types
from pathlib import Path
from itertools import product
from multiprocessing import Pool
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from physics import cassette_feed as cf
src = inspect.getsource(cf); n = 0
for a, b in (("if flip else 0.0\n        q =", "if flip else 0.0\n        ang += START\n        q ="), ("d.qpos[:3] = [PAWL_HOME * 0.001, 0, 0]", "d.qpos[:3] = [PAWL_HOME * 0.001, 0, START]")):
    assert a in src; src = src.replace(a, b)
def make(start):
    m = types.ModuleType("physics.cf2"); m.__package__ = "physics"; m.__file__ = cf.__file__; m.START = start; exec(compile(src, "cf2", "exec"), m.__dict__); return m
def job(a):
    s, mu, p, dt = a; r = make(3.141592653589793 * s).run(mu=mu, dt=dt, preload=p)[0]; return dict(start=180*s, mu=mu, preload=p, dt=dt, ok=r["ok"], a=r["a"][:3], b=r["b"][:3], overlap=r["overlap_mm"], peak=r["peak"])
if __name__ == "__main__":
    J = list(product((0, 1), (.20, .25, .30, .35, .40), (.15, .20, .30), (.0001, .00005)))
    with Pool(4) as q: R = q.map(job, J, chunksize=2)
    for s in (0, 180): print(s, sum(r["ok"] for r in R if r["start"] == s), "/", len(R)//2)
    print(max(r["overlap"] for r in R), [r for r in R if not r["ok"]][:6])
    (Path(__file__).resolve().parents[1]/"out"/"kaset.json").write_text(json.dumps(R))
