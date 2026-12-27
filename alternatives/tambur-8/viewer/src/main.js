import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { M, buildWorld, DEG } from './scene.js';
import { Card } from './cards.js';
import { panels } from './panels.js';

const D = JSON.parse(document.getElementById('data').textContent), $ = id => document.getElementById(id);
const raw = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; };
const nf = (x, d = 2) => x.toFixed(d).replace('.', ',');
const { renderer, scene, machine: K } = buildWorld($('c'));
const camera = new THREE.PerspectiveCamera(38, 1, .03, 14); camera.up.set(0, 0, 1);
const ctl = new OrbitControls(camera, $('c')); ctl.enableDamping = true; ctl.dampingFactor = .12; ctl.minDistance = .12; ctl.maxDistance = 5; ctl.maxPolarAngle = 1.53;

// ---------- recordings ----------
const NAMES = { round: 'Tam el', shoe: 'Deste değişimi', split: 'Split', full: '33 kart toplama' }, loaded = {};
const FMT = ['q1', 'q2', 'z3', 'q4', 'p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'scoop', 'pl', 'cas', 'lid', 'bay', 'paddle', 'v', 'u1', 'u2'], C = Object.fromEntries(FMT.map((k, i) => [k, i]));
function load(k) {
  if (loaded[k]) return loaded[k];
  const r = D.rec[k], o = { k, n: r.n, fps: r.fps, w: r.armw, arm: new Float32Array(raw(r.arm)), phases: r.phases, lays: r.lays, r };
  o.cards = r.cards.map(c => new Card({ id: c.id, f: new Uint16Array(raw(c.f)), q: new Int16Array(raw(c.q)) }));
  o.group = new THREE.Group(); o.group.visible = false; o.cards.forEach(c => o.group.add(c.mesh)); scene.add(o.group);
  o.T = (o.n - 1) / o.fps; return loaded[k] = o;
}
let S = null, t = 0, playing = false, speed = 1, cam = 'genel', clearShell = false;

// ---------- cameras ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const CAMS = { genel: ['Genel', V(-1.45, 1.80, 1.45), V(0, .15, 0)], ust: ['Üstten', V(0, .16, 2.75), V(0, .20, 0)], krupiye: ['Krupiye arkası', V(-.75, -1.65, 1.25), V(0, .12, 0)], oyuncu: ['4. oyuncu', V(0, 1.55, .50), V(0, .35, 0)], takip: ['Takip'], besleyici: ['Besleyici', V(-.95, .15, .42), V(-.10, .03, -.05)] };
function setCam(k) {
  cam = k; document.querySelectorAll('#cams button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
  ctl.enabled = k !== 'takip'; camera.fov = 38; camera.updateProjectionMatrix();
  if (CAMS[k][1]) { const nar = camera.aspect < 1 ? 1.0 / Math.max(.55, camera.aspect) : camera.aspect < 1.25 ? 1.15 : 1; camera.position.copy(CAMS[k][1]).sub(CAMS[k][2]).multiplyScalar(nar).add(CAMS[k][2]); ctl.target.copy(CAMS[k][2]); if (k === 'ust') camera.position.y = .199; ctl.update(); }
}
const tmpA = V(), tmpB = V();
function follow() {
  if (cam === 'takip') { K.drum.getWorldPosition(tmpB); const a = Math.atan2(tmpB.x, tmpB.y + .25), r = .62; camera.position.set(tmpB.x + r * Math.sin(a + .9), tmpB.y + r * Math.cos(a + .9), .30); camera.lookAt(tmpB.x, tmpB.y, .03); }
}

// ---------- pose at time t ----------
const A = (c, i, u) => S.arm[i * S.w + c] * (1 - u) + S.arm[Math.min(S.n - 1, i + 1) * S.w + c] * u;
function pose() {
  const x = Math.min(S.n - 1.001, Math.max(0, t * S.fps)), i = Math.floor(x), u = x - i, a = k => A(C[k], i, u);
  K.l1.rotation.z = a('q1'); K.l2.rotation.z = a('q2'); K.q.position.z = a('z3'); K.q.rotation.z = a('q4');
  K.pads.forEach((p, k) => { p.position.z = A(4 + k, i, u); }); K.scoop.position.z = a('scoop'); K.pl.rotation.z = a('pl'); K.cas.rotation.y = a('cas'); K.cas.position.z = -.026 * Math.sin(a('cas')) ** 2; K.bay.position.x = a('bay'); K.lids.forEach(l => { l.position.x = a('lid'); }); K.paddle.rotation.y = a('paddle');
  S.cards.forEach(c => c.set(x)); hud(i, a('v'), Math.max(A(C.u1, i, 0), A(C.u2, i, 0)));
}
function hud(i, v, u) {
  const t0 = S.r.t_start ?? S.r.metrics.t0 ?? S.phases[0][0]; const tt = t - t0;
  $('clock').textContent = nf(Math.max(0, tt)) + ' s';
  let p = null; for (const q of S.phases) if (t >= q[0] - 1e-6) p = q;
  let s = p ? p[2] : 'Hazır'; if (S.k === 'round' && p?.[1] === 'deal') { const n = S.lays.filter(l => l.kind === 'initial' && l.rest <= t).length; s += `: ${n} / 16 kart`; }
  $('phase').textContent = s;
  $('live').textContent = `Tambur hızı ${nf(v, 1)} m/s · Eklem torku %${nf(u * 100, 0)}`;
  const tag = $('tag'); tag.hidden = true;
  if (S.lays && ['genel', 'ust', 'oyuncu', 'krupiye'].includes(cam)) {
    const l = S.lays.filter(l => l.rest <= t && t < l.rest + .45).pop();
    if (l) { const c = S.cards[l.i], q = V(c.cx, c.cy, .05).project(camera), prev = l.kind === 'initial' ? (l.i ? S.lays[l.i - 1].rest : S.r.t_start) : l.req; tag.hidden = false; tag.textContent = `${Math.round((l.rest - prev) * 1000)} ms`; tag.style.left = (q.x + 1) / 2 * W + 'px'; tag.style.top = (1 - q.y) / 2 * H + 'px'; }
  }
}

// ---------- timeline ----------
function drawTL() {
  const w = $('track').clientWidth, X = x => x / S.T * w; let s = `<line x1="0" x2="${w}" y1="26" y2="26" stroke="#3a424e" stroke-width="4" stroke-linecap="round"/><line id="prog" x1="0" x2="0" y1="26" y2="26" stroke="#c98a12" stroke-width="4" stroke-linecap="round"/>`;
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
function scen(k, go = true) { if (S) S.group.visible = false; S = load(k); S.group.visible = true; t = 0; press('scen', k); drawTL(); setPlay(go); dirty = true; }
Object.keys(NAMES).forEach(k => btn('scen', k, NAMES[k], () => scen(k)));
Object.entries(CAMS).forEach(([k, v]) => btn('cams', k, v[0], () => { setCam(k); if (k === 'besleyici' && !clearShell) shell(true); dirty = true; }));
{ const l = document.createElement('label'), c = document.createElement('input'); c.type = 'checkbox'; c.id = 'sh'; l.append(c, 'Şeffaf masa ve tambur'); c.addEventListener('change', () => shell(c.checked)); $('cams').append(l); }
function shell(v) { clearShell = v; $('sh').checked = v; for (const [m, o] of [[M.shell, .16], [M.felt, .22], [M.body, .12], [M.lid, .25]]) { m.transparent = true; m.opacity = v ? o : 1; m.depthWrite = !v; m.needsUpdate = true; } dirty = true; }
[[1, '1×'], [.5, '½×'], [.2, '⅕×'], [.05, '1/20×']].forEach(([s, n]) => btn('speed', s, n, () => { speed = s; press('speed', s); }));
$('play').addEventListener('click', () => { if (!playing && t >= S.T - .02) t = 0; setPlay(!playing); });
addEventListener('keydown', e => { if (e.target.closest('input,button,summary') && e.code === 'Space') return; if (e.code === 'Space') { e.preventDefault(); $('play').click(); } if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') { setPlay(false); t = Math.max(0, Math.min(S.T, t + (e.code === 'ArrowRight' ? .02 : -.02))); dirty = true; } });
const P = panels(D), tab = k => { press('tabs', k); $('body').innerHTML = P[k][1]; $('body').scrollTop = 0; };
Object.entries(P).forEach(([k, v]) => btn('tabs', k, v[0], () => tab(k)));
$('body').addEventListener('click', e => { const g = e.target.closest('[data-t]'); if (g) { if (S.k !== 'round') scen('round'); t = +g.dataset.t; setPlay(false); dirty = true; } });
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
size(); scen('round', !location.hash.includes('still')); setCam('genel'); press('speed', 1); tab('sonuc');
window.__view = (o) => { window.__still = true; if (o.s) scen(o.s, false); if (o.cam) setCam(o.cam); if (o.shell != null) shell(o.shell); if (o.tab) tab(o.tab); setPlay(false); t = o.t ?? t; size(); draw(); return { calls: renderer.info.render.calls, tris: renderer.info.render.triangles }; };
window.__world = { scene, K, get S() { return S; }, camera };
requestAnimationFrame(loop);
