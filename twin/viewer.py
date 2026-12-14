"""Self-contained HTML playback of logged rounds (no network, no dependencies)."""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Dealer twin playback</title>
<style>
 body{margin:0;font:13px/1.4 -apple-system,Segoe UI,sans-serif;background:#111;color:#ddd}
 header{display:flex;gap:12px;align-items:center;padding:8px 12px;background:#1b1b1b;flex-wrap:wrap}
 canvas{display:block;margin:0 auto;background:#0b3d2a}
 .chip{padding:2px 8px;border-radius:10px;background:#333}
 .ok{background:#1f5f2f}.bad{background:#7a2020}
 table{border-collapse:collapse;margin:8px auto}td,th{padding:2px 10px;border-bottom:1px solid #333;text-align:right}
 td:first-child,th:first-child{text-align:left}
 input[type=range]{width:420px}
</style></head><body>
<header>
 <button id="play">Play</button>
 <label>speed <select id="speed"><option>0.25</option><option>0.5</option><option selected>1</option><option>2</option><option>4</option><option>10</option></select></label>
 <input id="scrub" type="range" min="0" max="1000" value="0">
 <span id="clock" class="chip"></span><span id="state" class="chip"></span>
 <span id="chips"></span>
</header>
<canvas id="c" width="1100" height="640"></canvas>
<div id="summary"></div>
<script>
const P = __PARAMS__, EV = __EVENTS__, SUM = __SUMMARY__;
const G = P.geometry, cv = document.getElementById('c'), cx = cv.getContext('2d');
const SC = 560, OX = cv.width/2, OY = 70;              // world metres -> pixels
const px = p => [OX + p[0]*SC, OY + p[1]*SC];
const tEnd = EV.length ? EV[EV.length-1].t + 1500 : 1000;
const moves = EV.filter(e => e.kind==='move');
const ease = u => u<.5 ? 2*u*u : 1-Math.pow(-2*u+2,2)/2;

function robotAt(T){
  let pos = G.shoe_box_pick, tool='pad', sweep=false;
  for (const m of moves){
    if (m.t > T) break;
    if (T < m.t1){ const u = ease((T-m.t)/(m.t1-m.t||1));
      return {p:[m.frm[0]+(m.to[0]-m.frm[0])*u, m.frm[1]+(m.to[1]-m.frm[1])*u], tool:m.tool, sweep:!!m.sweep}; }
    pos = m.to; tool = m.tool; sweep=false;
  }
  return {p:pos, tool, sweep};
}
function cardsAt(T){
  const cards = [];
  for (const e of EV){
    if (e.t > T) break;
    if (e.kind==='place') cards.push({pos:e.pos, card:e.card, up:e.face_up});
    else if (e.kind==='reveal'){ const c = nearest(cards, e.pos); if (c) c.up = true; }
    else if (e.kind==='rearrange'){ const c = nearest(cards, e.frm); if (c) c.pos = e.to; }
    else if (e.kind==='collected'){ const c = nearest(cards, e.pos); if (c) cards.splice(cards.indexOf(c),1); }
    else if (e.kind==='cleared') cards.length = 0;
  }
  return cards;
}
function nearest(cards, p){ let best=null, bd=1e9;
  for (const c of cards){ const d = Math.hypot(c.pos[0]-p[0], c.pos[1]-p[1]); if (d<bd){bd=d;best=c;} }
  return bd < 0.03 ? best : null; }
function carriedAt(T){ let n=0;
  for (const e of EV){ if (e.t > T) break;
    if (e.kind==='pick' && e.t1<=T) n++; else if (e.kind==='place') n--; else if (e.kind==='burn') n-=e.n; }
  return Math.max(0,n); }
function lastOf(kind, T, f){ let v=null; for (const e of EV){ if (e.t>T) break; if (e.kind===kind && (!f||f(e))) v=e; } return v; }

function rectAt(p, w, h, ang, fill, stroke){
  const [x,y] = px(p); cx.save(); cx.translate(x,y); cx.rotate(ang);
  cx.fillStyle=fill; cx.fillRect(-w*SC/2,-h*SC/2,w*SC,h*SC);
  if (stroke){cx.strokeStyle=stroke; cx.strokeRect(-w*SC/2,-h*SC/2,w*SC,h*SC);} cx.restore(); }
const angOf = p => -Math.atan2(p[0]-G.j1[0], p[1]-G.j1[1]);

function ik(t){ // 2-link SCARA, elbow outboard
  const l = G.reach_m/2, x=t[0]-G.j1[0], y=t[1]-G.j1[1], r=Math.min(Math.hypot(x,y), 2*l-1e-6);
  const a = Math.atan2(y,x), b = Math.acos(r/(2*l)), s = x>=0 ? 1 : -1;
  return [G.j1[0]+l*Math.cos(a+s*b), G.j1[1]+l*Math.sin(a+s*b)];
}

function draw(T){
  cx.clearRect(0,0,cv.width,cv.height);
  // felt
  cx.fillStyle='#0f5a3c'; cx.beginPath();
  cx.arc(OX+G.j1[0]*SC, OY+G.j1[1]*SC, 0.88*SC, Math.PI/2-1.48, Math.PI/2+1.48); cx.lineTo(OX-0.5*SC,OY+0.12*SC); cx.lineTo(OX+0.5*SC,OY+0.12*SC); cx.fill();
  cx.fillStyle='#4a3a2a'; cx.fillRect(OX-0.55*SC, OY-0.12*SC, 1.1*SC, 0.12*SC); // dealer side
  cx.strokeStyle='#2c7a55'; cx.lineWidth=1;
  G.spot_angles_deg.forEach((a,i)=>{ const r=G.spot_radius_m+0.05, th=a*Math.PI/180;
    const [x,y]=px([Math.sin(th)*r, Math.cos(th)*r]); cx.beginPath(); cx.arc(x,y,0.07*SC,0,7); cx.stroke();
    cx.fillStyle='#7fbf9f'; cx.fillText('S'+(i+1), x-7, y+0.11*SC); });
  rectAt(G.shoe_box_pick, 0.09, 0.12, 0, '#222', '#aaa'); rectAt(G.discard_bin, 0.10, 0.12, 0, '#3a2a1a', '#a85');
  cx.fillStyle='#bbb'; let [sx,sy]=px(G.shoe_box_pick); cx.fillText('shoe box', sx-22, sy-40);
  [sx,sy]=px(G.discard_bin); cx.fillText('bin', sx-8, sy-40);
  // cards
  for (const c of cardsAt(T)){
    rectAt(c.pos, 0.063, 0.088, angOf(c.pos), c.up ? '#f4f1e8' : '#8b1e2d', '#222');
    if (c.up){ const [x,y]=px(c.pos); const red='hd'.includes(c.card[1]);
      cx.fillStyle = red ? '#c00' : '#111'; cx.font='bold 13px sans-serif';
      cx.fillText(c.card[0]+{s:'♠',h:'♥',d:'♦',c:'♣'}[c.card[1]], x-9, y+4); cx.font='13px sans-serif'; }
  }
  // arm
  const R = robotAt(T), el = ik(R.p);
  cx.strokeStyle='#ccc'; cx.lineWidth=10; cx.lineCap='round'; cx.beginPath();
  cx.moveTo(...px(G.j1)); cx.lineTo(...px(el)); cx.lineTo(...px(R.p)); cx.stroke(); cx.lineWidth=1;
  const ang = angOf(R.p);
  if (R.tool==='scoop') rectAt(R.p, 0.12, 0.05, ang, R.sweep ? '#e0a030' : '#a07020', '#fff');
  else { rectAt(R.p, 0.29, 0.115, ang, 'rgba(60,60,70,.85)', '#ddd');
    const n = carriedAt(T); cx.fillStyle='#fff'; const [x,y]=px(R.p); cx.fillText(n+' card'+(n===1?'':'s'), x-20, y+4); }
  cx.fillStyle='#666'; cx.beginPath(); cx.arc(...px(G.j1), 12, 0, 7); cx.fill();
  // header
  document.getElementById('clock').textContent = (T/1000).toFixed(2)+' s';
  const st = lastOf('state', T); document.getElementById('state').textContent = st ? st.state + (st.round ? ' · round '+st.round : '') : '';
  const dt2 = lastOf('metric', T, e=>e.name==='DT2'), tc = lastOf('cleared', T);
  const chip = (name, v, target) => v==null ? '' : `<span class="chip ${v<target?'ok':'bad'}">${name} ${v.toFixed(0)} ms</span> `;
  document.getElementById('chips').innerHTML = chip('DT2', dt2&&dt2.value, P.targets.deal_ms) + chip('cleanup', tc&&tc.value, P.targets.cleanup_ms);
}

let T=0, playing=false, last=null;
const scrub=document.getElementById('scrub'), speed=document.getElementById('speed');
document.getElementById('play').onclick = e => { playing=!playing; e.target.textContent = playing?'Pause':'Play'; last=null; };
scrub.oninput = () => { T = scrub.value/1000*tEnd; draw(T); };
function tick(ts){ if (playing){ if (last!=null) T += (ts-last)*parseFloat(speed.value); last=ts;
  if (T>tEnd){T=tEnd; playing=false;} scrub.value = T/tEnd*1000; draw(T);} requestAnimationFrame(tick); }
const q = new URLSearchParams(location.search);
if (q.get('t')) { T = parseFloat(q.get('t'))*1000; scrub.value = T/tEnd*1000; }
requestAnimationFrame(tick); draw(T);

// campaign summary
const rows = Object.entries(SUM.metrics).filter(([k,v])=>v.n).map(([k,v]) =>
  `<tr><td>${k}</td><td>${v.n}</td><td>${v.p50}</td><td>${v.p99}</td><td>${v.max}</td><td>${v.target??''}</td>
   <td>${v.meets_p99==null?'':(v.meets_p99?'meets':'MISSES')}</td></tr>`).join('');
document.getElementById('summary').innerHTML = `<table><tr><th>Monte Carlo (${SUM.rounds} rounds, ${SUM.profile}, ${SUM.n_pads} pads, ${SUM.rule}, scoop ${SUM.scoop_mode}) ms</th><th>n</th><th>p50</th><th>p99</th><th>max</th><th>target</th><th></th></tr>${rows}</table>
<p style="text-align:center;color:#888">All values modelled from params; nothing measured. ${SUM.rounds_per_hour} rounds/hour.</p>`;
</script></body></html>
"""


def write_html(path: str | Path, params: dict, events: list[dict], summary: dict) -> None:
    html = (TEMPLATE.replace("__PARAMS__", json.dumps(params))
            .replace("__EVENTS__", json.dumps(sorted(events, key=lambda e: e["t"])))
            .replace("__SUMMARY__", json.dumps(summary)))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(html)
