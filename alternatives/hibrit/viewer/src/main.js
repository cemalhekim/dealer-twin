import {lab} from './lab04.js';
import {schedule} from './stack03.js';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { M, buildWorld, buildShoe, pol, SEATS, DEG } from './scene.js';
import { Card } from './cards.js';
import { panels } from './panels.js';

const D = JSON.parse(document.getElementById('data').textContent), $ = id => document.getElementById(id);
const raw = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; };
const nf = (x, d = 2) => x.toFixed(d).replace('.', ',');
const { renderer, scene, machine: K } = buildWorld($('c'));
const camera = new THREE.PerspectiveCamera(38, 1, .03, 14); camera.up.set(0, 0, 1);
const ctl = new OrbitControls(camera, $('c')); ctl.enableDamping = true; ctl.dampingFactor = .12; ctl.minDistance = .12; ctl.maxDistance = 5; ctl.maxPolarAngle = 1.53;
const spareA = buildShoe(.08), spareB = buildShoe(1), dockA = buildShoe(1); scene.add(spareA, spareB, dockA);
{ const a = -154 * DEG, p = pol(.45, a), t = [.03 * Math.cos(a), -.03 * Math.sin(a)]; dockA.position.set(p.x + t[0], p.y + t[1], .112); dockA.rotation.z = -a; }

// ---------- recordings ----------
const lab4=typeof H04!=='undefined' && H04?lab(scene,K,D.data):null;
const NAMES = lab4?{cam:'A · Çeneler',belt:'B · Bant',packet:'C · Paket',jam:'A · Sıkışma'}:{ round: 'Tam el', shoe: 'Deste değişimi', split: 'Split', full: '33 kart toplama' }, loaded = {};
function load(k) {
  if (loaded[k]) return loaded[k];
  const r = D.rec[lab4?"full":k], o = { k, n: r.n, fps: r.fps, w: r.armw, arm: new Float32Array(raw(r.arm)), load: new Float32Array(raw(r.load)), speed: new Float32Array(raw(r.speed)), phases: r.phases, lays: r.lays, r };
  o.cards = r.cards.map(c => new Card({ id: c.id, f: new Uint16Array(raw(c.f)), q: new Int16Array(raw(c.q)) }));
  o.group = new THREE.Group(); o.group.visible = false; o.cards.forEach(c => o.group.add(c.mesh)); scene.add(o.group);
  if (r.shoe) { o.shoe = new Float32Array(raw(r.shoe)); o.shoe2 = new Float32Array(raw(r.shoe2)); }
  o.roll = new Float32Array(o.n); for (let i = 1; i < o.n; i++) o.roll[i] = o.roll[i - 1] + Math.abs(o.arm[i * o.w + 6]) / o.fps;
  o.T = (o.n - 1) / o.fps; if(r.plan){
    o.jobs=schedule(r.plan,o.T);
    const flip=o.jobs.find(q=>q.flip);
    o.phases=[...o.phases.map(p=>p[2]==='Kartlar kutuda'?[p[0],p[1],'Tepsi']:p),[o.T,'sort','İstifleme'],...(flip?[[flip.turn,'flip','Çevirme']]:[]),[o.jobs.at(-1).stacked,'done','Hazır']];
    o.T=o.jobs.at(-1).end+.6;
  }
  if(lab4)lab4.setup(o);
  return loaded[k] = o;
}
let S = null, t = 0, playing = false, speed = 1, cam = 'genel', clearShell = false;

// ---------- cameras ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const CAMS = { genel: ['Genel', V(-1.35, 1.95, 1.60), V(0, .17, 0)], ust: ['Üstten', V(0, .16, 2.75), V(0, .20, 0)], krupiye: ['Krupiye arkası', V(.45, -1.85, 1.35), V(0, .18, 0)], oyuncu: ['4. oyuncu', V(0, 1.55, .50), V(0, .35, 0)], takip: ['Takip'], kesit: ['Kesit'] };
if (D.results.h02) {
  CAMS.kutu = ['Arka kutu', V(1.55,-1.23,.84), V(.41,0,-.04)];
  CAMS.kanat = ['Kanat', V(.16,.76,.20),V(.01,.4,.02)];
}
if(D.results.h03){
 CAMS.istif=['İstif',V(.64,-.79,.65),V(.63,-.225,-.16)];
 CAMS.kaset=['Kaset',V(1.055,-.362,.045),V(.842,-.228,-.118)];
}
if(lab4){
 for(const k of Object.keys(CAMS)) if(!['genel','ust','kutu'].includes(k))delete CAMS[k];
 CAMS.tepsi=['Tepsi',V(.54,-.58,.81),V(.54,-.205,0)];
 CAMS.agiz=['Çıkış',V(.86,-.60,.32),V(.535,-.28,-.015)];
 CAMS.el=['Paket',V(.89,-.58,.46),V(.53,-.125,0)];
 CAMS.yakin=['Yakın takip'];
}
function setCam(k) {
  cam = k; document.querySelectorAll('#cams button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
  ctl.enabled = !['takip', 'kesit'].includes(k); camera.fov = k === 'kesit' ? 18 : 38; camera.updateProjectionMatrix();
  if (CAMS[k][1]) { const nar = camera.aspect < 1 ? 1.0 / Math.max(.55, camera.aspect) : camera.aspect < 1.25 ? 1.15 : 1; camera.position.copy(CAMS[k][1]).sub(CAMS[k][2]).multiplyScalar(nar).add(CAMS[k][2]); ctl.target.copy(CAMS[k][2]); if (k === 'ust') camera.position.y = .199; ctl.update(); }
}
const tmpA = V(), tmpB = V();
function follow(f) {
  if(cam==='yakin'){const p=K.head.getWorldPosition(tmpA);camera.position.copy(p).add(tmpB.set(.26,.27,.11));camera.lookAt(p.x,p.y,.018);}
  if (cam === 'takip') { camera.position.copy(K.head.localToWorld(tmpA.set(-.46, .44, .165))); camera.lookAt(K.head.localToWorld(tmpB.set(-.05, .02, .055))); }
  if (cam === 'kesit') { camera.position.copy(K.head.localToWorld(tmpA.set(-.10, .72, .13))); camera.lookAt(K.head.localToWorld(tmpB.set(-.012, 0, .078))); }
}

// ---------- pose at time t ----------
const A = (c, i, u) => S.arm[i * S.w + c] * (1 - u) + S.arm[Math.min(S.n - 1, i + 1) * S.w + c] * u;
function pose() {
  const x = Math.min(S.n - 1.001, Math.max(0, (lab4 && S.k==="packet" ? .15 : t) * S.fps)), i = Math.floor(x), u = x - i;
  const q1 = A(0, i, u), q2 = A(1, i, u); K.l1.rotation.z = q1; K.l2.rotation.z = q2; K.quill.rotation.z = -A(2, i, u) - q1 - q2; K.quill.position.z = A(3, i, u); K.blade.position.z = A(4, i, u); K.paddle.rotation.y = A(5, i, u);
  const v = A(6, i, u), roll = S.roll[i] * (1 - u) + S.roll[Math.min(S.n - 1, i + 1)] * u;
  K.rollers.forEach(c => { c.rotation.y = -c.userData.s * (roll / c.userData.r) % (2 * Math.PI); });
  K.flap.rotation.y = (S.arm[i * S.w + 6] >= 0 ? -1 : 1) * -.35;
  K.finger.visible = S.w > 7; if (S.w > 7) K.finger.position.z = A(7, i, u);
  S.cards.forEach(c => c.set(x));
  if (S.shoe) {
    K.shoe.visible = false; dockA.visible = false; [[S.shoe, spareA], [S.shoe2, spareB]].forEach(([a, m]) => { m.visible = true; const g = j => a[i * 7 + j] * (1 - u) + a[Math.min(S.n - 1, i + 1) * 7 + j] * u; m.position.set(g(0), g(1), g(2)); m.quaternion.set(g(4), g(5), g(6), g(3)).normalize(); });
  } else { K.shoe.visible = true; dockA.visible = true; spareA.visible = spareB.visible = false; }
  hud(i, v);
  if(lab4) {
    const status=lab4.draw(S,t);
    $('phase').textContent=status[0]; $('live').textContent=status[1];
    $('clock').textContent=nf(Math.max(0,t-(S.k==='packet'?0:.15)))+' s';
  }
  if(K.stack){
    const status=K.stack(S,t);
    if(status){
      $('phase').textContent=status.phase+' · '+status.count+' / '+S.jobs.length;
      $('live').textContent='İstifleme · hareket planı  /  '+nf(t-S.jobs[0].begin)+' s';
      $('tag').hidden=true;
    }
  }
}
function hud(i, v) {
  const t0 = S.r.t_start ?? S.r.metrics.t0 ?? S.phases[0][0]; const tt = t - t0;
  $('clock').textContent = nf(Math.max(0, tt)) + ' s';
  let p = null; for (const q of S.phases) if (t >= q[0] - 1e-6) p = q;
  let s = p ? p[2] : 'Hazır'; if (S.k === 'round' && p?.[1] === 'deal') { const n = S.lays.filter(l => l.kind === 'initial' && l.rest <= t).length; s += `: ${n} / 16 kart`; }
  $('phase').textContent = s;
  $('live').textContent = `Başlık ${nf(S.speed[i], 1)} m/s · ${D.results.h02 ? "Model yükü" : "Robot torku"} %${nf(S.load[i], 0)} · Merdane ${nf(Math.abs(v), 1)} m/s`;
  const tag = $('tag'); tag.hidden = true;
  if (S.lays && ['genel', 'ust', 'oyuncu', 'krupiye'].includes(cam)) {
    const l = S.lays.filter(l => l.rest <= t && t < l.rest + .45).pop();
    if (l) { const c = S.cards[l.i], q = V(c.cx, c.cy, .05).project(camera), prev = l.kind === 'initial' ? (l.i ? S.lays[l.i - 1].rest : S.r.t_start) : l.req; tag.hidden = false; tag.textContent = `${Math.round((l.rest - prev) * 1000)} ms`; tag.style.left = (q.x + 1) / 2 * W + 'px'; tag.style.top = (1 - q.y) / 2 * H + 'px'; }
  }
}

// ---------- timeline ----------
function drawTL() {
  const w = $('track').clientWidth, X = x => x / S.T * w; let s = `<line x1="0" x2="${w}" y1="26" y2="26" stroke="#3a424e" stroke-width="4" stroke-linecap="round"/><line id="prog" x1="0" x2="0" y1="26" y2="26" stroke="#1fa39a" stroke-width="4" stroke-linecap="round"/>`;
  (S.lays || []).forEach(l => { s += `<line x1="${X(l.rest)}" x2="${X(l.rest)}" y1="33" y2="40" stroke="#a7aeb8" stroke-width="1.5"/>`; });
  let last = -1e3; S.phases.forEach((p, i) => { const x = X(p[0]), nx = i + 1 < S.phases.length ? X(S.phases[i + 1][0]) : w; s += `<line x1="${x}" x2="${x}" y1="18" y2="34" stroke="#efefef" stroke-width="1.5"/>`; const cw = p[2].length * 6.3; if (cw < nx - x + 4 && x > last) { s += `<text x="${x}" y="12" fill="#a7aeb8" font-size="12">${p[2]}</text>`; last = x + cw; } });
  $('tl').innerHTML = s + '<circle id="knob" r="8" cy="26" fill="#fff"/>'; knob();
}
function knob() { const x = t / S.T * $('track').clientWidth; $('knob')?.setAttribute('cx', x); $('prog')?.setAttribute('x2', x); }
const seek = e => { const b = $('track').getBoundingClientRect(); t = Math.max(0, Math.min(1, (e.clientX - b.left) / b.width)) * S.T; dirty = true; };
$('track').addEventListener('pointerdown', e => { $('track').setPointerCapture(e.pointerId); seek(e); }); $('track').addEventListener('pointermove', e => { if (e.buttons) seek(e); });

// ---------- controls ----------
const btn = (p, k, txt, f) => { const b = document.createElement('button'); b.textContent = txt; b.dataset.k = k; b.addEventListener('click', f); $(p).append(b); return b; };
const press = (p, k) => document.querySelectorAll(`#${p} button`).forEach(b => b.setAttribute('aria-pressed', b.dataset.k === String(k)));
function setPlay(v) { playing = v; $('play').innerHTML = v ? '<svg viewBox="0 0 18 18"><path d="M3 2h4v14H3zM11 2h4v14h-4z"/></svg>' : '<svg viewBox="0 0 18 18"><path d="M4 1.5v15l12-7.5z"/></svg>'; }
function scen(k, go = true) { if (S) S.group.visible = false; S = load(k); S.group.visible = true; t = 0; press('scen', k); if(lab4){setCam(k==='packet'?'genel':'tepsi');tab(k)} drawTL(); setPlay(go); dirty = true; }
Object.keys(NAMES).forEach(k => btn('scen', k, NAMES[k], () => scen(k)));
Object.entries(CAMS).forEach(([k, v]) => btn('cams', k, v[0], () => { setCam(k); if (k === 'kesit' && !clearShell) shell(true); dirty = true; }));
{ const l = document.createElement('label'), c = document.createElement('input'); c.type = 'checkbox'; c.id = 'sh'; l.append(c, 'Şeffaf gövde'); c.addEventListener('change', () => shell(c.checked)); $('cams').append(l); }
function shell(v) { clearShell = v; $('sh').checked = v; K.shell.visible = M.cover.visible = !v; dirty = true; }
[...(D.results.h03?[[8,'8×'],[4,'4×']]:[]),[1, '1×'], [.5, '½×'], [.2, '⅕×'], [.05, '1/20×']].forEach(([s, n]) => btn('speed', s, n, () => { speed = s; press('speed', s); }));
$('play').addEventListener('click', () => { if (!playing && t >= S.T - .02) t = 0; setPlay(!playing); });
addEventListener('keydown', e => { if (e.target.closest('input,button,summary') && e.code === 'Space') return; if (e.code === 'Space') { e.preventDefault(); $('play').click(); } if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') { setPlay(false); t = Math.max(0, Math.min(S.T, t + (e.code === 'ArrowRight' ? .02 : -.02))); dirty = true; } });
const P = panels(D), tab = k => { press('tabs', k); $('body').innerHTML = P[k][1]; $('body').scrollTop = 0; };
Object.entries(P).forEach(([k, v]) => btn('tabs', k, v[0], () => lab4 ? scen(k) : tab(k)));
$('body').addEventListener('click', e => { const g = e.target.closest('[data-t]'); if (g) { const which=g.dataset.scene||'round';if(S.k!==which)scen(which);if(g.dataset.cam)setCam(g.dataset.cam); t = +g.dataset.t; setPlay(false); dirty = true; } });
const tipOn = e => { const g = e.target.closest?.('[data-tip]'), T = $('tip'); if (!g) { T.style.display = 'none'; return; } T.textContent = g.dataset.tip; T.style.display = 'block'; T.style.left = Math.min(innerWidth - T.offsetWidth - 8, e.clientX + 12) + 'px'; T.style.top = e.clientY - T.offsetHeight - 10 + 'px'; };
addEventListener('pointermove', tipOn); addEventListener('pointerdown', tipOn);

// ---------- loop ----------
let W = 1, H = 1, dirty = true, prevT = 0;
function size() { const s = $('c').parentElement; W = s.clientWidth; H = s.clientHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(W, H, false); camera.aspect = W / H; camera.updateProjectionMatrix(); if (S) drawTL(); if (CAMS[cam][1]) setCam(cam); dirty = true; }
ctl.addEventListener('change', () => { dirty = true; });
function draw() { pose(); follow(); knob(); renderer.render(scene, camera); }
function loop(now) {
  const dt = Math.min(.1, (now - prevT) / 1000); prevT = now;
  if (playing) { t += dt * speed; if (t >= S.T) { t = S.T; setPlay(false); } dirty = true; }
  if (ctl.enabled) ctl.update(); if (dirty) { dirty = false; draw(); }
  if (!window.__still) requestAnimationFrame(loop);
}
new ResizeObserver(size).observe($('c').parentElement);
size(); scen(lab4?'packet':D.results.h03?'full':'round', !location.hash.includes('still')); setCam(lab4?'genel':D.results.h03?'istif':'genel'); press('speed', 1); tab(lab4?'packet':'sonuc');
window.__view = (o) => { window.__still = true; if (o.s) scen(o.s, false); if (o.cam) setCam(o.cam); if (o.shell != null) shell(o.shell); if (o.tab) tab(o.tab); setPlay(false); t = o.t ?? t; size(); draw(); return { calls: renderer.info.render.calls, tris: renderer.info.render.triangles }; };
window.__world = { scene, K, get S() { return S; }, camera };
requestAnimationFrame(loop);
