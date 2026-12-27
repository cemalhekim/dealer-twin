export {box,cyl,std};
import {attach} from './stack03.js';
const sorting=typeof H03!=='undefined' && H03;
import {retrofit} from './console02.js';
const nextCell = typeof H02 !== 'undefined' && H02;
// Static scene and the moving machine. World units are metres, z is up, players sit on the +y side.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

export const DEG = Math.PI / 180;
export const SEATS = [-69, -46, -23, 0, 23, 46, 69];
const SEAT_R = 0.64, DEALER_R = 0.40, SLOT = [.330, .710, -.150, 0], BASE = [0, -.13], L1 = nextCell ? .38 : .45, L2 = nextCell ? .42 : .40, RING = .1865, RH = .038;      // same numbers as hibrit/cell.py
const T0 = -0.030, ZB = 0.052, RB = 0.040, BEND = 70 * DEG, W = 0.092;      // channel, same numbers as orbit/params.py
export const pol = (r, a, z = 0) => new THREE.Vector3(r * Math.sin(a), r * Math.cos(a), z);
const inArm = (t, r, a) => new THREE.Vector2(t * Math.cos(a) + r * Math.sin(a), -t * Math.sin(a) + r * Math.cos(a));

const std = (color, rough = .5, metal = 0, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...o });
export const M = {
  alu: std(0xd9dde2, .32, .85), dark: std(0x23272e, .45, .5), white: std(0xf1efe9, .38, .05), accent: std(0x1fa39a, .42, .1),
  rubber: std(0x30343a, .9, 0), steel: std(0xb8bec6, .22, 1), wood: std(0x3b2419, .5, .05), pit: std(0x0b0d10, .95, 0),
  clear: new THREE.MeshPhysicalMaterial({ color: 0xcfe6f5, roughness: .08, transparent: true, opacity: .26, side: THREE.DoubleSide, depthWrite: false }),
  guide: std(0xe8b23a, .4, .5, { side: THREE.DoubleSide, transparent: true, opacity: .38, depthWrite: false }),
  cover: std(0xf1efe9, .38, .05), shell: std(0xf1efe9, .38, .05, { transparent: true, opacity: 1 }),
  shoe: new THREE.MeshPhysicalMaterial({ color: 0x9fb4c4, roughness: .12, transparent: true, opacity: .32, side: THREE.DoubleSide, depthWrite: false }),
};
function box(w, d, h, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}
function cyl(r, h, mat, x = 0, y = 0, z = 0, axis = 'z', seg = 48) {
  const g = new THREE.CylinderGeometry(r, r, h, seg); if (axis === 'z') g.rotateX(Math.PI / 2); if (axis === 'x') g.rotateZ(Math.PI / 2);
  const m = new THREE.Mesh(g, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}

// ---------- table ----------
const B = { x0: -1.05, x1: 1.05, y0: -0.70, y1: 1.05 };
function outline(R, back) {
  const s = new THREE.Shape(); const a = Math.asin(Math.min(1, back / R)); const n = 96;
  for (let i = 0; i <= n; i++) { const u = -a + (Math.PI + 2 * a) * i / n; const f = i ? 'lineTo' : 'moveTo'; s[f](R * Math.cos(u), R * Math.sin(u)); }
  s.closePath(); return s;
}
function feltTexture() {
  const S = 1400, c = document.createElement('canvas'); c.width = Math.round((B.x1 - B.x0) * S); c.height = Math.round((B.y1 - B.y0) * S);
  const g = c.getContext('2d'); g.fillStyle = '#4a1826'; g.fillRect(0, 0, c.width, c.height);
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 90000; i++) { g.fillStyle = rnd() > .5 ? 'rgba(255,255,255,.028)' : 'rgba(0,0,0,.045)'; g.fillRect(rnd() * c.width, rnd() * c.height, 3, 2); }
  const X = x => (x - B.x0) * S, Y = y => (B.y1 - y) * S;
  const line = 'rgba(236,222,190,.8)';
  g.strokeStyle = line; g.lineWidth = 3;
  const place = (r, a, f) => { const p = pol(r, a); g.save(); g.translate(X(p.x), Y(p.y)); g.rotate(a + Math.PI); f(); g.restore(); };
  const rr = (w, h, r) => { g.beginPath(); g.roundRect(-w * S / 2, -h * S / 2, w * S, h * S, r * S); g.stroke(); };
  SEATS.forEach((d, i) => {
    place(SEAT_R, d * DEG, () => rr(.075, .100, .007));
    place(.835, d * DEG, () => { g.beginPath(); g.arc(0, 0, .046 * S, 0, 7); g.stroke(); });
    place(.925, d * DEG, () => { g.fillStyle = line; g.font = `600 ${.034 * S}px "Segoe UI",system-ui,sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(i + 1), 0, 0); });
  });
  const arc = (txt, r, size, col) => {
    g.fillStyle = col; g.font = `600 ${size * S}px Georgia,"Times New Roman",serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const w = [...txt].map(ch => g.measureText(ch).width / S + size * .12); const tot = w.reduce((a, b) => a + b, 0); let s = tot / 2;
    [...txt].forEach((ch, i) => { s -= w[i] / 2; place(r, s / r, () => g.fillText(ch, 0, 0)); s -= w[i] / 2; });
  };
  arc('BLACKJACK 3:2 ÖDER', .533, .034, 'rgba(236,222,190,.92)');
  arc('KRUPİYE 17’DE DURUR', .484, .017, 'rgba(236,222,190,.65)');
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function uvFlat(g) {
  const p = g.attributes.position, uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) { uv[2 * i] = (p.getX(i) - B.x0) / (B.x1 - B.x0); uv[2 * i + 1] = (p.getY(i) - B.y0) / (B.y1 - B.y0); }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}
function rectHole(t0, t1, r0, r1, a) { const p = new THREE.Path(); [[t0, r0], [t1, r0], [t1, r1], [t0, r1]].forEach(([t, r], i) => { const v = inArm(t, r, a); p[i ? 'lineTo' : 'moveTo'](v.x, v.y); }); p.closePath(); return p; }

function buildTable(scene) {
  if(nextCell) retrofit(scene,{outline,box,cyl,M,std,uvFlat,feltTexture});
  else {
  const top = outline(.97, .60), rq = g => { const p = new THREE.Path(); [[0, 2], [1, 2], [1, 3], [0, 3]].forEach(([a, b], i) => p[i ? 'lineTo' : 'moveTo'](SLOT[a] + (a ? g : -g), SLOT[b] + (b > 2 ? g : -g))); p.closePath(); return p; }; top.holes.push(rq(0));
  const felt = new THREE.Mesh(uvFlat(new THREE.ShapeGeometry(top, 48)), new THREE.MeshStandardMaterial({ map: feltTexture(), roughness: .95 }));
  felt.position.z = -.0002; felt.receiveShadow = true; scene.add(felt);
  const rail = outline(1.045, .665); rail.holes.push(new THREE.Path(outline(.965, .595).getPoints()));
  const rm = new THREE.Mesh(new THREE.ExtrudeGeometry(rail, { depth: .022, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 5, curveSegments: 48 }), M.wood);
  rm.position.z = -.018; rm.castShadow = rm.receiveShadow = true; scene.add(rm);
  const body = outline(.95, .58); body.holes.push(rq(.006));
  const bm = new THREE.Mesh(new THREE.ExtrudeGeometry(body, { depth: .16, bevelEnabled: false, curveSegments: 32 }), std(0x1d2127, .8)); bm.position.z = -.185; scene.add(bm);
  scene.add(cyl(.16, .62, std(0x1d2127, .7), 0, .1, -.49), cyl(.42, .03, std(0x15181d, .7), 0, .1, -.80, 'z', 64));
  const cx = (SLOT[0] + SLOT[1]) / 2, cy = (SLOT[2] + SLOT[3]) / 2, w = SLOT[1] - SLOT[0], d = SLOT[3] - SLOT[2], bin = new THREE.Group();
  bin.add(box(w, d, .004, M.pit, cx, cy, -.212), box(w, .003, .205, M.pit, cx, SLOT[2] - .002, -.108), box(w, .003, .205, M.pit, cx, SLOT[3] + .002, -.108), box(.003, d, .205, M.pit, SLOT[0] - .002, cy, -.108), box(.003, d, .205, M.pit, SLOT[1] + .002, cy, -.108));
  bin.traverse(o => { o.castShadow = false; }); const e = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(w, d)), new THREE.LineBasicMaterial({ color: 0x1fa39a })); e.position.set(cx, cy, .0006); scene.add(bin, e);
  }
  // chips
  const cols = [0xc8413b, 0x2f8f63, 0x2b62c4, 0xe0a030, 0x7a4cc0];
  SEATS.forEach((d, i) => { const p = pol(.835, d * DEG); for (let k = 0; k < 2 + (i * 5) % 4; k++) { const c = cyl(.0195, .0033, std(cols[(i + (k >> 1)) % 5], .5), p.x + .0006 * ((k * 7) % 3 - 1), p.y, .0017 + k * .0034, 'z', 32); scene.add(c); const e = cyl(.0125, .0034, std(0xf1efe9, .6), p.x + .0006 * ((k * 7) % 3 - 1), p.y, .00172 + k * .0034, 'z', 24); scene.add(e); } });
  // pocket of the turning plate, two shoe docks
  if(!nextCell){ const pk = new THREE.Mesh(new THREE.PlaneGeometry(.067, .088), M.pit); pk.position.set(-.0365, DEALER_R, -.0001); scene.add(pk); }
  // one post carries both docks; it stands where neither the ring nor the head ever passes (checked with post.py)
  const px = -.126, py = -.168; scene.add(box(.028, .034, .137, M.dark, px, py, .0685), box(.070, .076, .006, M.dark, nextCell ? px-.015 : px, py, .003));
  for (const a of [-128, -154]) {
    const g = new THREE.Group(), t = -a * DEG; g.rotation.z = t; g.add(box(.040, .058, .046, M.dark, .030, .370, .112), box(.040, .006, .040, M.accent, .030, .4005, .112)); scene.add(g);
    const ex = .030 * Math.cos(t) - .362 * Math.sin(t), ey = .030 * Math.sin(t) + .362 * Math.cos(t), beam = box(Math.hypot(ex - px, ey - py), .024, .040, M.dark, (ex + px) / 2, (ey + py) / 2, .112); beam.rotation.z = Math.atan2(ey - py, ex - px); scene.add(beam);
  }
}

// ---------- shoe and feeder head ----------
function stackTexture() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 8; const g = c.getContext('2d');
  for (let i = 0; i < 512; i++) { const v = 205 + ((i * 7919) % 45); g.fillStyle = i % 4 ? `rgb(${v},${v},${v - 6})` : '#8a8a86'; g.fillRect(i, 0, 1, 8); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const stackMat = () => new THREE.MeshStandardMaterial({ map: stackTexture(), roughness: .8 });
export function buildShoe(full = 1) {
  const g = new THREE.Group(), L = .119 * full;
  const st = new THREE.Mesh(new THREE.BoxGeometry(L, .088, .063), stackMat()); st.position.set(-.0595 + L / 2, 0, -.001); st.castShadow = true; g.add(st);
  const sh = new THREE.Mesh(new THREE.BoxGeometry(.130, .094, .067), M.shoe); g.add(sh);
  const e = new THREE.LineSegments(new THREE.EdgesGeometry(sh.geometry), new THREE.LineBasicMaterial({ color: 0x7f93a3 })); g.add(e);
  g.add(box(.0008, .092, .067, M.cover, -.0646, 0, 0), box(.015, .0012, .068, M.cover, -.0575, .0472, 0), box(.015, .0012, .068, M.cover, -.0575, -.0472, 0), box(.025, .0014, .072, M.cover, -.0625, -.0545, .002), box(.0014, .008, .068, M.cover, -.0508, -.0508, 0));      // opaque front of the shoe with its light flange
  g.add(box(.004, .090, .062, M.accent, -.0595 + L + .003, 0, -.001));                      // follower
  g.add(cyl(.0025, .128, M.steel, 0, .0505, .02, 'x', 16));                                 // follower screw
  return g;
}
function ribbon(pts) {
  const v = [], idx = [];
  pts.forEach(([t, z], i) => { v.push(t, -W / 2, z, t, W / 2, z); if (i) { const k = 2 * i; idx.push(k - 2, k - 1, k, k, k - 1, k + 1); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(idx); g.computeVertexNormals();
  return new THREE.Mesh(g, M.guide);
}
function buildHead() {
  const g = new THREE.Group(), inner = new THREE.Group(), rollers = [];
  const G = .0016;
  for (const s of [-1, 1]) {
    inner.add(ribbon([[T0 + s * G, .077], [T0 + s * G, ZB]]));
    for (const sg of [-1, 1]) { const p = []; for (let k = 0; k <= 18; k++) { const u = BEND * k / 18, R = RB - s * sg * G; p.push([T0 + sg * (RB - R * Math.cos(u)), ZB - R * Math.sin(u)]); } inner.add(ribbon(p)); }
  }
  const nip = (t, z, ang, r1, r2) => { for (const [s, r] of [[1, r1], [-1, r2]]) for (const y of [-.026, .026]) { const c = cyl(r, .018, M.rubber, t + s * Math.cos(ang) * (r + .00015), y, z + s * Math.sin(ang) * (r + .00015), 'y', 24);
    const mk = box(r * .5, .0184, r * 1.6, M.accent); mk.castShadow = false; c.add(mk); c.userData = { s, r }; inner.add(c); rollers.push(c); } };
  const ex = 20 * DEG, n = [-RB + RB * Math.cos(BEND) - .006 * Math.cos(ex), ZB - RB * Math.sin(BEND) - .006 * Math.sin(ex)];
  nip(T0, ZB + .006, Math.PI, .008, .008); nip(T0 + n[0], n[1], Math.PI - (Math.PI / 2 - ex), .008, .004); nip(T0 - n[0], n[1], Math.PI / 2 - ex, .008, .004);
  const cam = box(.012, .020, .020, M.dark, T0 - .0265, .0, .092); inner.add(cam, cyl(.006, .008, M.steel, T0 - .0175, 0, .092, 'x', 24));      // face reader looks at the card in the throat
  inner.add(cyl(.0085, .012, std(0x2b62c4, .4), T0 - .0215, .036, .092, 'x', 24));            // double sheet sensor
  const flap = box(.0012, .088, .011, M.accent, 0, 0, -.0055); const fg = new THREE.Group(); fg.position.set(T0, 0, ZB - .001); fg.add(flap); inner.add(fg);
  g.add(inner);
  const shell = new THREE.Group();
  const wall = (w, d, h, x, y, z0) => shell.add(box(w, d, h, M.shell, x, y, z0 + h / 2));      // skirt open below; the rear edge is higher, face-up cards leave under it
  for (const y of [-.0508, .0508]) { wall(.162, .0024, .069, .007, y, .008); }
  wall(.054, .0014, .073, -.047, .0513, .077); wall(.036, .0014, .073, -.056, -.0513, .077); wall(.054, .104, .0014, -.047, 0, .1493);      // opaque cover over the waiting card; the shoe leaves on the dealer side
  wall(.0024, .104, .134, -.0728, 0, .016); wall(.0024, .104, .069, .0868, 0, .008);
  const hold = box(.0662, .092, .0012, M.guide, .053, 0, .0091); hold.rotation.y = Math.atan2(.005, .066); inner.add(hold);      // keeps a face-down card from springing up
  g.add(shell);
  shell.add(box(.012, .030, .036, M.dark, -.056, .066, .040), cyl(.011, .03, M.alu, -.030, .067, .058, 'y', 24), cyl(.011, .03, M.alu, -.030, -.067, .024, 'y', 24));   // motors
  const yoke = new THREE.Group(); yoke.add(cyl(.030, .012, M.alu, 0, 0, .160), box(.080, .100, .008, M.dark, -.030, 0, .1545)); g.add(yoke);
  return { g, shell, rollers, flap: fg };
}

// ---------- robot ----------
const pill = (L, r0, r1, h, mat) => { const s = new THREE.Shape(), a = Math.asin((r0 - r1) / L); s.absarc(0, 0, r0, Math.PI / 2 - a, 1.5 * Math.PI + a, false); s.absarc(L, 0, r1, -Math.PI / 2 + a, Math.PI / 2 - a, false); s.closePath(); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: true, bevelSize: .006, bevelThickness: .006, bevelSegments: 4, curveSegments: 40 }), mat); m.castShadow = m.receiveShadow = true; return m; };
function arcWall(R, d, a0, a1, h, mat) { const s = new THREE.Shape(); s.absarc(0, 0, R + d, a0, a1, false); s.absarc(0, 0, R, a1, a0, true); s.closePath(); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 64 }), mat); m.castShadow = true; return m; }

function label() {
  const c = document.createElement('canvas'); c.width = 768; c.height = 96; const g = c.getContext('2d'); g.fillStyle = '#23272e'; g.font = '700 66px "Segoe UI",system-ui,sans-serif'; g.textBaseline = 'middle'; g.fillText(typeof H04!=='undefined' && H04 ? 'H04' : sorting ? 'H03' : nextCell ? 'H02' : 'HİBRİT', 20, 50); g.fillStyle = '#1fa39a'; g.fillRect(280, 44, 460, 12);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return new THREE.Mesh(new THREE.PlaneGeometry(.24, .03), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: .5 }));
}
export function buildMachine(scene) {
  const b = new THREE.Group(); b.position.set(BASE[0], BASE[1], 0); scene.add(b);
  b.add(box(.19, .19, .014, M.dark, 0, 0, .007), cyl(.080, .255, M.white, 0, 0, .14, 'z', 64), cyl(.0815, .012, M.accent, 0, 0, .225, 'z', 64), box(.12, .06, .16, M.white, 0, -.080, .095));
  const l1 = new THREE.Group(); b.add(l1); const p1 = pill(L1, .080, .066, .062, M.white); p1.position.z = .282; l1.add(p1, cyl(.050, .012, M.dark, 0, 0, .356), cyl(.055, .012, M.dark, L1, 0, .356));
  const lb = label(); lb.position.set(L1 / 2, 0, .3512); l1.add(lb);
  const l2 = new THREE.Group(); l2.position.x = L1; l1.add(l2); const p2 = pill(L2, .068, .050, .085, M.white); p2.position.z = .370; const p3 = pill(.33, .052, .040, .060, M.white); p3.position.set(.03, 0, .466); l2.add(p2, p3, cyl(.052, .010, M.accent, L2, 0, .364));
  b.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, -.09, .16], [0, -.13, .38], [0, -.05, .56], [0, 0, .60]].map(a => new THREE.Vector3(...a))), 40, .011, 12), M.rubber), cyl(.018, .05, M.dark, 0, 0, .60));
  l1.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, 0, .61], [.14, 0, .68], [.33, 0, .67], [L1, 0, .58]].map(a => new THREE.Vector3(...a))), 48, .011, 12), M.rubber));
  if(nextCell){
    // Sleeve bridges the elbow cover and the cable entry.
    l1.add(cyl(.019,.080,M.rubber,L1,0,.548),cyl(.024,.014,M.steel,L1,0,.526));
    l2.add(cyl(.046,.032,M.dark,L2,0,.464),cyl(.028,.014,M.alu,L2,0,.487));
    b.add(cyl(.068,.036,M.dark,0,0,.266));
  }
  const quill = new THREE.Group(); quill.position.x = L2; l2.add(quill); quill.add(cyl(.0125, .46, M.steel, 0, 0, .400, 'z', 32), cyl(.018, .012, M.dark, 0, 0, .632));
  const head = new THREE.Group(); quill.add(head); if(nextCell) head.add(cyl(.024,.012,M.dark,0,0,.168)); const h = buildHead(); head.add(h.g);
  const shoe = buildShoe(1); shoe.position.set(.030, 0, .112); head.add(shoe);
  const finger = new THREE.Group(); finger.add(cyl(.004, .11, M.steel, 0, 0, .072, 'z', 16), box(.012, .054, .008, M.dark, 0, 0, .016)); for (const y of [-.022, .022]) { const e = new THREE.Mesh(new THREE.SphereGeometry(.006, 20, 14), M.accent); e.position.set(0, y, .006); finger.add(e); }
  finger.add(box(.040, .012, .010, M.dark, .018, 0, .125)); finger.position.x = -.105; finger.visible = false; head.add(finger);
  // half ring with a clear roof; three short cylinders carry it
  const blade = new THREE.Group(); head.add(blade); const H = 105 * DEG, w = arcWall(RING, .002, Math.PI - H, Math.PI + H, RH, M.clear), lp = arcWall(RING, .0024, Math.PI - H, Math.PI + H, .004, M.accent); blade.add(w, lp);
  const rs = new THREE.Shape(); rs.absarc(0, 0, RING, Math.PI / 2, 1.5 * Math.PI, false); rs.lineTo(0, -.083); rs.lineTo(-.078, -.083); rs.lineTo(-.078, .083); rs.lineTo(0, .083); rs.closePath();
  const fh = new THREE.Path(); [[-.095, -.032], [-.115, -.032], [-.115, .032], [-.095, .032]].forEach(([x, y], i) => fh[i ? 'lineTo' : 'moveTo'](x, y)); fh.closePath(); rs.holes.push(fh);
  const roof = new THREE.Mesh(new THREE.ExtrudeGeometry(rs, { depth: .0012, bevelEnabled: false, curveSegments: 48 }), M.clear); roof.position.z = RH; blade.add(roof);
  for (const [x, y] of [[-.092, 0], [-.050, .098], [-.050, -.098]]) { if (x < -.05) { for (const q of [-.045, .045]) { blade.add(cyl(.0024, .080, M.steel, x, q, RH + .040, 'z', 12)); head.add(cyl(.0065, .044, M.alu, x, q, .134, 'z', 20)); } head.add(box(.030, .110, .006, M.dark, -.083, 0, .1545)); } else { blade.add(cyl(.0024, .080, M.steel, x, y, RH + .040, 'z', 12)); head.add(cyl(.0065, .044, M.alu, x, y, .134, 'z', 20), box(.026, .060, .006, M.dark, x, y * .76, .1575)); } }
  const paddle = new THREE.Group(); paddle.position.set(0, DEALER_R, 0); paddle.add(box(.063, .084, .002, M.dark, -.0365, 0, -.00095));
  for (const [x, y] of [[-.055, -.028], [-.055, .028], [-.018, -.028], [-.018, .028], [-.0365, 0]]) { const c = cyl(.007, .0003, M.accent, x, y, .0002, 'z', 24); c.castShadow = false; paddle.add(c); } scene.add(paddle);
  if(nextCell) {
    for(const y of [-.035,.035]) paddle.add(box(.006,.006,.0016,M.dark,-.0025,y,-.00095));
  }
  return { l1, l2, quill, head, shoe, finger, blade, paddle, shell: h.shell, rollers: h.rollers, flap: h.flap };
}

export function buildWorld(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x11151b); scene.fog = new THREE.Fog(0x11151b, 4, 9);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .42;
  const key = new THREE.DirectionalLight(0xfff1de, 2.3); key.position.set(-1.1, 1.2, 2.6); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 4; key.shadow.bias = -.0002; key.shadow.normalBias = .0006;
  Object.assign(key.shadow.camera, { left: -1.15, right: 1.15, top: 1.15, bottom: -1.15, near: .5, far: 6 }); scene.add(key);
  const rim = new THREE.DirectionalLight(0xa9c8ff, .7); rim.position.set(1.6, -1.6, 1.4); scene.add(rim);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(7, 64), std(0x171b21, .85)); floor.position.z = -.815; floor.receiveShadow = true; scene.add(floor);
  buildTable(scene); const machine = buildMachine(scene);
  if(sorting) machine.stack=attach(scene,{box,cyl,M,std});
  return { renderer, scene, machine };
}
