import inspect, math, statistics, sys
from physics import flip_bench as f, run_scenario as r
src=inspect.getsource(r.build_scenario)
for mode in sys.argv[1:]:
 code=src.replace('if k != HOLE:', 'if False:') if mode!='normal' else src
 if mode.startswith('fast'): code=code.replace('dur=.260','dur=.230')
 ns=vars(r).copy()
 exec(code,ns)
 f.build_scenario=ns['build_scenario']
 s,m,d=f.schedule('draw2' if mode.endswith('40') else 'p35')
 ts=r.timing_summary(dict(marks=m,clear_t=None))['deal_cycles']
 print(mode,ts,statistics.mean(ts),sum(ts),flush=True)
 if mode=='normal':continue
 d.trace_ids=None
 def probe(model,data,script):
  if d.trace_ids is None:
   d.trace_ids=[data.body(r.card_name(r.HOLE))]
   d.origin=data.body('tool')
   d.phase=0
  d.probe(model,data,script)
 result=r.run(fps=5,script=(s,m),drive=d,probe=probe,t_stop=m['release'][-1]+.07)['raw']
 errors=[]
 for snap,(n,x,y,*_) in zip(result['release_snap'],r.deal_plan()):
  p,q=snap[n]
  errors.append((round(math.hypot(p[0]-x,p[1]-y)*1000,3),round(float(r.quat_to_mat(q)[2,2]),4)))
 print(mode,errors,d.overloads,flush=True)
