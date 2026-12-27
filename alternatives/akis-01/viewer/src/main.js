import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { buildWorld } from './scene.js';
import { Card } from './cards.js';
import { panels } from './panels.js';

const D = JSON.parse(document.getElementById('data').textContent), $ = id => document.getElementById(id);
const raw = s => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; };
const nf = (x, d = 2) => x.toFixed(d).replace('.', ',');
const { renderer, scene, machine: K } = buildWorld($('c'), D.geo);
const camera = new THREE.PerspectiveCamera(38, 1, .03, 14); camera.up.set(0, 0, 1);
const ctl = new OrbitControls(camera, $('c')); ctl.enableDamping = true; ctl.dampingFactor = .12; ctl.minDistance = .12; ctl.maxDistance = 5; ctl.maxPolarAngle = 1.53;
// ---------- recordings ----------
const NAMES = { round: 'Tam el', split: 'Split', full: '33 kart', shoe: 'Deste değişimi' }, loaded = {};
function load(k) {
  if (loaded[k]) return loaded[k];
  const r = D.rec[k], o = { k, n: r.n, fps: r.fps, zv: new Int16Array(raw(r.zv)), bv: new Int16Array(raw(r.bv)), gs: new Uint8Array(raw(r.gs)), drop: new Uint8Array(raw(r.drop)), phases: r.phases, lays: r.lays, r };
  o.cards = r.cards.map(c => new Card({ id: c.id, f: new Uint16Array(raw(c.f)), q: new Int16Array(raw(c.q)) }));
  o.group = new THREE.Group(); o.group.visible = false; o.cards.forEach(c => o.group.add(c.mesh)); scene.add(o.group);
  const sum = (v, w) => { const a = new Float32Array(o.n * w); for (let i = 1; i < o.n; i++) for (let j = 0; j < w; j++) a[i * w + j] = a[(i - 1) * w + j] + v[(i - 1) * w + j] / 1000 / o.fps; return a; };
  o.zs = sum(o.zv, r.nz); o.bs = sum(o.bv, r.nb); o.zi = D.geo.zones.map(z => r.zones.findIndex(q => q.join() === z.join())); o.feed = r.cards.map((c, i) => o.cards[i].f[0]).sort((a, b) => a - b);
  if (r.shift) o.shift = new Float32Array(raw(r.shift));
  o.T = (o.n - 1) / o.fps; return loaded[k] = o;
}
let S = null, t = 0, playing = false, speed = 1, cam = 'genel', xray = false;

// ---------- cameras ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const CAMS = { genel: ['Genel', V(-.80, 2.62, 1.62), V(0, .47, -.10)], ust: ['Üstten', V(0, .52, 2.55), V(0, .52, 0)], krupiye: ['Krupiye yanı', V(.35, -1.15, 1.15), V(0, .48, 0)], oyuncu: ['4. oyuncu', V(-.03, 1.62, .46), V(-.03, .52, 0)], alt: ['Masanın içi', V(-1.10, 2.35, .95), V(-.02, .46, -.08)], kesit: ['Çıkış kesiti', V(.03, 1.95, .13), V(.095, .62, -.020)], cevir: ['Kart çevirme', V(-.16, -.90, .05), V(-.185, .36, -.062)] };
const INNER = ['alt', 'kesit', 'cevir'], FOV = { kesit: 11.5, cevir: 13 };
function setCam(k) {
  const was = INNER.includes(cam), inn = INNER.includes(k); cam = k; document.querySelectorAll('#cams button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
  if (inn !== was || inn) setX(inn);
  K.car.visible = K.feed.visible = k !== 'cevir'; camera.fov = FOV[k] || 38; camera.updateProjectionMatrix();
  const c = CAMS[k], nar = camera.aspect < 1 ? 1 / Math.max(.55, camera.aspect) : camera.aspect < 1.25 ? 1.15 : 1; camera.position.copy(c[1]).sub(c[2]).multiplyScalar(nar).add(c[2]); ctl.target.copy(c[2]); if (k === 'ust') camera.position.y = .5215; ctl.update(); dirty = true;
}
function setX(v) { xray = v; const s = $('sh'); if (s) s.checked = v; K.xray(v, cam === 'cevir'); dirty = true; }

// ---------- pose at time t ----------
const roll = new Float32Array(D.geo.zones.length);
function pose() {
  const x = Math.min(S.n - 1.001, Math.max(0, t * S.fps)), i = Math.floor(x), u = x - i, L = (a, w, j) => a[i * w + j] * (1 - u) + a[(i + 1) * w + j] * u;
  S.zi.forEach((j, k) => { roll[k] = j < 0 ? 0 : L(S.zs, S.r.nz, j); }); K.spin(roll);
  K.belts.forEach((b, j) => { b.t.offset.x = -(L(S.bs, S.r.nb, j) * b.k) % 1; });
  S.r.gates.forEach((g, j) => { const f = K.gates[g]; if (!f) return; const up = S.gs[i * S.r.gates.length + j]; f.rotation.y = up ? 0 : 0; f.children[0].position.set(-.015, 0, up ? -.0042 : -.0050); f.children[0].rotation.y = up ? -.25 : 0; });
  S.cards.forEach(c => c.set(x));
  let out = 0; while (out < S.feed.length && S.feed[out] <= x) out++;
  const sh = S.shift ? L(S.shift, 1, 0) : 0; K.car.position.x = S.shift ? sh : 0;
  if (S.shift) { K.stack(0, 6); K.stack(1, 416 - out); } else { K.stack(0, 416 - out); K.stack(1, 416); }
  K.floor.position.z = -.0632 - S.drop[i] * .0003;
  hud(i);
}
function hud(i) {
  const t0 = S.r.t_start, tt = t - t0; $('clock').textContent = nf(Math.max(0, tt)) + ' s';
  let p = null; for (const q of S.phases) if (t >= q[0] - 1e-6) p = q;
  let s = p ? p[2] : 'Hazır'; if (p?.[1] === 'deal') s += `: ${S.lays.filter(l => l.kind === 'initial' && l.rest <= t).length} / 16 kart`;
  $('phase').textContent = s;
  let v = 0, n = 0; for (let j = 0; j < S.r.nz; j++) { const a = Math.abs(S.zv[i * S.r.nz + j]) / 1000; v = Math.max(v, a); if (a > .02) n++; }
  $('live').textContent = `Çalışan bölge ${n} / ${S.r.nz} · En hızlı merdane ${nf(v, 1)} m/s`;
  const tag = $('tag'); tag.hidden = true;
  if (['genel', 'ust', 'oyuncu', 'krupiye'].includes(cam)) {
    const l = S.lays.filter(l => l.rest <= t && t < l.rest + .45).pop();
    if (l && (!p || p[1] !== 'clear')) { const c = S.cards[l.i], q = V(c.cx, c.cy, .03).project(camera), prev = l.kind === 'initial' ? (S.lays.indexOf(l) ? S.lays[S.lays.indexOf(l) - 1].rest : S.r.t_start) : l.req; tag.hidden = false; tag.textContent = `${Math.round((l.rest - prev) * 1000)} ms`; tag.style.left = (q.x + 1) / 2 * W + 'px'; tag.style.top = (1 - q.y) / 2 * H + 'px'; }
  }
}

// ---------- timeline ----------
function drawTL() {
  const w = $('track').clientWidth, X = x => x / S.T * w; let s = `<line x1="0" x2="${w}" y1="26" y2="26" stroke="#3a424e" stroke-width="4" stroke-linecap="round"/><line id="prog" x1="0" x2="0" y1="26" y2="26" stroke="#e8622c" stroke-width="4" stroke-linecap="round"/>`;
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
Object.entries(CAMS).forEach(([k, v]) => btn('cams', k, v[0], () => setCam(k)));
{ const l = document.createElement('label'), c = document.createElement('input'); c.type = 'checkbox'; c.id = 'sh'; l.append(c, 'Masayı saydam yap'); c.addEventListener('change', () => setX(c.checked)); $('cams').append(l); }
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
function size() { const s = $('c').parentElement; W = s.clientWidth; H = s.clientHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(W, H, false); camera.aspect = W / H; camera.updateProjectionMatrix(); if (S) drawTL();  dirty = true; }
ctl.addEventListener('change', () => { dirty = true; });
function draw() { pose(); knob(); renderer.render(scene, camera); }
function loop(now) {
  const dt = Math.min(.1, (now - prevT) / 1000); prevT = now;
  if (playing) { t += dt * speed; if (t >= S.T) { t = S.T; setPlay(false); } dirty = true; }
  ctl.update(); if (dirty) { dirty = false; draw(); }
  if (!window.__still) requestAnimationFrame(loop);
}
new ResizeObserver(size).observe($('c').parentElement);
size(); K.xray(false); scen('round', !location.hash.includes('still')); setCam('genel'); press('speed', 1); tab('sonuc');
window.__view = (o) => { window.__still = true; if (o.s) scen(o.s, false); if (o.cam) setCam(o.cam); if (o.x != null) setX(o.x); if (o.tab) tab(o.tab); setPlay(false); t = o.t ?? t; size(); draw(); return { calls: renderer.info.render.calls, tris: renderer.info.render.triangles }; };
window.__world = { scene, K, get S() { return S; }, camera };
requestAnimationFrame(loop);
