// Static scene and the moving machine. World units are metres, z is up, players sit on the +y side.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

export const DEG = Math.PI / 180;
export const SEATS = [-69, -46, -23, 0, 23, 46, 69];
const SEAT_R = 0.64, DEALER_R = 0.40, SLOT = [.330, .710, -.150, 0], LD = [0, .150], PIT = .180, FEED = 225 * DEG;       // same numbers as tambur/params.py
export const pol = (r, a, z = 0) => new THREE.Vector3(r * Math.sin(a), r * Math.cos(a), z);

const std = (color, rough = .5, metal = 0, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...o });
export const M = {
  alu: std(0xd9dde2, .32, .85), dark: std(0x23272e, .45, .5), white: std(0xf1efe9, .38, .05), accent: std(0xe2a01c, .42, .1),
  rubber: std(0x30343a, .9, 0), steel: std(0xb8bec6, .22, 1), wood: std(0x3b2419, .5, .05), pit: std(0x0b0d10, .95, 0),
  clear: new THREE.MeshPhysicalMaterial({ color: 0xcfe6f5, roughness: .08, transparent: true, opacity: .26, side: THREE.DoubleSide, depthWrite: false }),
  foam: std(0x2f6fd0, .85), tray: std(0x4a525d, .55, .3), stack: std(0xe9e7df, .8),
  shell: std(0xeceae4, .36, .05, { transparent: true, opacity: 1 }), smoke: new THREE.MeshPhysicalMaterial({ color: 0x9fb4c4, roughness: .12, transparent: true, opacity: .28, side: THREE.DoubleSide, depthWrite: false }),
  lid: std(0x1b4f48, .9, 0), felt: null, body: std(0x1d2127, .8, 0, { transparent: true, opacity: 1 }),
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
  const g = c.getContext('2d'); g.fillStyle = '#11403a'; g.fillRect(0, 0, c.width, c.height);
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
  for (const x of [.178, .1075, .035]) { g.save(); g.translate(X(x), Y(DEALER_R)); rr(.069, .094, .006); g.restore(); }
  const arc = (txt, r, size, col) => {
    g.fillStyle = col; g.font = `600 ${size * S}px Georgia,"Times New Roman",serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const w = [...txt].map(ch => g.measureText(ch).width / S + size * .12); const tot = w.reduce((a, b) => a + b, 0); let s = tot / 2;
    [...txt].forEach((ch, i) => { s -= w[i] / 2; place(r, s / r, () => g.fillText(ch, 0, 0)); s -= w[i] / 2; });
  };
  arc('BLACKJACK 3:2 ÖDER', .745, .030, 'rgba(236,222,190,.92)');
  arc('KRUPİYE 17’DE DURUR', .497, .016, 'rgba(236,222,190,.65)');
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function uvFlat(g) {
  const p = g.attributes.position, uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) { uv[2 * i] = (p.getX(i) - B.x0) / (B.x1 - B.x0); uv[2 * i + 1] = (p.getY(i) - B.y0) / (B.y1 - B.y0); }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}

function buildTable(scene) {
  const holes = s => { const c = new THREE.Path(); c.absarc(LD[0], LD[1], PIT, 0, 2 * Math.PI, true); s.holes.push(c); const q = new THREE.Path(); [[0, 2], [1, 2], [1, 3], [0, 3]].forEach(([a, b], i) => q[i ? 'lineTo' : 'moveTo'](SLOT[a], SLOT[b])); q.closePath(); s.holes.push(q); return s; };
  M.felt = new THREE.MeshStandardMaterial({ map: feltTexture(), roughness: .95, transparent: true, opacity: 1 });
  const felt = new THREE.Mesh(uvFlat(new THREE.ShapeGeometry(holes(outline(.97, .60)), 64)), M.felt); felt.position.z = -.0004; felt.receiveShadow = true; scene.add(felt);
  const rail = outline(1.045, .665); rail.holes.push(new THREE.Path(outline(.965, .595).getPoints()));
  const rm = new THREE.Mesh(new THREE.ExtrudeGeometry(rail, { depth: .022, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 5, curveSegments: 48 }), M.wood); rm.position.z = -.018; rm.castShadow = rm.receiveShadow = true; scene.add(rm);
  const apron = new THREE.Mesh(new THREE.ExtrudeGeometry((() => { const o = outline(.95, .58); o.holes.push(new THREE.Path(outline(.935, .565).getPoints())); return o; })(), { depth: .19, bevelEnabled: false, curveSegments: 40 }), M.body); apron.position.z = -.215; scene.add(apron);
  const floor = new THREE.Mesh(new THREE.ShapeGeometry(outline(.95, .58), 48), std(0x14171c, .9)); floor.position.z = -.216; floor.receiveShadow = true; scene.add(floor);
  scene.add(cyl(.16, .58, std(0x1d2127, .7), 0, .1, -.51), cyl(.42, .03, std(0x15181d, .7), 0, .1, -.80, 'z', 64));
  const cx = (SLOT[0] + SLOT[1]) / 2, cy = (SLOT[2] + SLOT[3]) / 2, w = SLOT[1] - SLOT[0], d = SLOT[3] - SLOT[2], bin = new THREE.Group();
  bin.add(box(w, d, .004, M.pit, cx, cy, -.212), box(w, .003, .205, M.pit, cx, SLOT[2] - .002, -.108), box(w, .003, .205, M.pit, cx, SLOT[3] + .002, -.108), box(.003, d, .205, M.pit, SLOT[0] - .002, cy, -.108), box(.003, d, .205, M.pit, SLOT[1] + .002, cy, -.108));
  bin.traverse(o => { o.castShadow = false; }); const e = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(w, d)), new THREE.LineBasicMaterial({ color: 0xe2a01c })); e.position.set(cx, cy, .0006); scene.add(bin, e);
  const ring = new THREE.Mesh(new THREE.RingGeometry(PIT, PIT + .003, 96), M.steel); ring.position.set(LD[0], LD[1], .0004); scene.add(ring);
  const pk = new THREE.Mesh(new THREE.PlaneGeometry(.067, .088), M.pit); pk.position.set(.0355, DEALER_R, -.00025); scene.add(pk);
  const cols = [0xc8413b, 0x2f8f63, 0x2b62c4, 0xe0a030, 0x7a4cc0];
  SEATS.forEach((d, i) => { const p = pol(.835, d * DEG); for (let k = 0; k < 2 + (i * 5) % 4; k++) { const x = p.x + .0006 * ((k * 7) % 3 - 1); scene.add(cyl(.0195, .0033, std(cols[(i + (k >> 1)) % 5], .5), x, p.y, .0017 + k * .0034, 'z', 32), cyl(.0125, .0034, std(0xf1efe9, .6), x, p.y, .00172 + k * .0034, 'z', 24)); } });
}

function stackTex() {
  const c = document.createElement('canvas'); c.width = 8; c.height = 512; const g = c.getContext('2d');
  for (let i = 0; i < 512; i++) { const v = 205 + ((i * 7919) % 45); g.fillStyle = i % 4 ? `rgb(${v},${v},${v - 6})` : '#8a8a86'; g.fillRect(0, i, 8, 1); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// ---------- loader under the table ----------
function buildLoader(scene, K) {
  const pl = new THREE.Group(); pl.position.set(LD[0], LD[1], -.0185); scene.add(pl); pl.add(cyl(.058, .010, M.alu, 0, 0, -.009), cyl(.012, .11, M.steel, 0, 0, -.068), cyl(.045, .06, M.dark, 0, 0, -.15));
  for (let k = 0; k < 8; k++) { const n = new THREE.Group(); n.rotation.z = -k * Math.PI / 4 - Math.PI / 2; const y = .126; n.add(box(.065, .092, .0035, M.tray, 0, y, -.0018), box(.0018, .09, .003, M.alu, -.0333, y, .0004), box(.0018, .09, .003, M.alu, .0333, y, .0004), box(.020, .002, .003, M.accent, 0, y - .0455, .0004)); pl.add(n); }
  const f = new THREE.Group(); f.position.set(LD[0], LD[1], -.0171); f.rotation.z = FEED - Math.PI / 2; scene.add(f);
  const cas = new THREE.Group(); cas.position.y = .235; f.add(cas); for (const s of [-1, 1]) { cas.add(box(.067, .091, .0012, M.smoke, 0, 0, s * .0018), box(.002, .091, .005, M.accent, s * .0335, 0, 0)); }
  f.add(cyl(.0065, .040, M.rubber, 0, .298, .0072, 'x', 24), box(.030, .016, .010, M.dark, .040, .298, .0065), box(.022, .022, .022, M.dark, .048, .235, -.045), cyl(.012, .034, M.alu, 0, .290, -.004, 'x', 24));
  const bay = new THREE.Group(); bay.position.y = .330; f.add(bay); const sm = new THREE.MeshStandardMaterial({ map: stackTex(), roughness: .8 });
  for (const x of [0, .110]) { const st = new THREE.Mesh(new THREE.BoxGeometry(.063, .088, .120), sm); st.position.set(x, 0, -.0610); bay.add(st, box(.072, .096, .128, M.smoke, x, 0, -.0625), box(.070, .092, .004, M.accent, x, 0, -.128)); }
  const rail = box(.36, .012, .008, M.steel, 0, .330, -.140); f.add(rail);
  K.lids = [1, -1].map(s => { const g = new THREE.Group(); g.position.set(LD[0], LD[1], -.0042); g.rotation.z = FEED - Math.PI / 2 + (s > 0 ? Math.PI : 0); const sh = new THREE.Shape(); sh.absarc(0, 0, .185, -Math.PI / 2, Math.PI / 2); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: .0016, bevelEnabled: false, curveSegments: 48 }), M.lid); m.position.z = -.0008; m.receiveShadow = true; const i = new THREE.Group(); i.add(m); g.add(i); scene.add(g); return i; });
  Object.assign(K, { pl, cas, bay });
}

// ---------- robot and drum ----------
const pill = (L, r0, r1, h, mat) => { const s = new THREE.Shape(), a = Math.asin((r0 - r1) / L); s.absarc(0, 0, r0, Math.PI / 2 - a, 1.5 * Math.PI + a, false); s.absarc(L, 0, r1, -Math.PI / 2 + a, Math.PI / 2 - a, false); s.closePath(); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: true, bevelSize: .006, bevelThickness: .006, bevelSegments: 4, curveSegments: 40 }), mat); m.castShadow = m.receiveShadow = true; return m; };
function arcWall(R, d, a0, a1, h, mat) { const s = new THREE.Shape(); s.absarc(0, 0, R + d, a0, a1, false); s.absarc(0, 0, R, a1, a0, true); s.closePath(); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 64 }), mat); m.castShadow = true; return m; }
function buildRobot(scene, K) {
  const b = new THREE.Group(); b.position.set(0, -.25, 0); scene.add(b); b.add(box(.20, .20, .014, M.dark, 0, 0, .007), cyl(.082, .235, M.white, 0, 0, .13, 'z', 64), cyl(.0835, .012, M.accent, 0, 0, .205, 'z', 64), box(.13, .07, .16, M.white, 0, -.085, .095));
  const l1 = new THREE.Group(); b.add(l1); const p1 = pill(.4, .080, .066, .062, M.white); p1.position.z = .262; l1.add(p1, cyl(.050, .012, M.dark, 0, 0, .336), cyl(.055, .012, M.dark, .4, 0, .336));
  const l2 = new THREE.Group(); l2.position.x = .4; l1.add(l2); const p2 = pill(.4, .068, .050, .085, M.white); p2.position.z = .350; const p3 = pill(.33, .052, .040, .060, M.white); p3.position.set(.03, 0, .446); l2.add(p2, p3, cyl(.052, .010, M.accent, .4, 0, .344));
  const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, -.09, .16], [0, -.13, .36], [0, -.06, .56], [.12, 0, .60], [.30, .0, .56], [.36, 0, .50]].map(a => new THREE.Vector3(...a))), 48, .011, 12), M.rubber); K.tube = tube;
  const q = new THREE.Group(); q.position.x = .4; l2.add(q); const shaft = cyl(.0125, .52, M.steel, 0, 0, .345, 'z', 32); q.add(shaft, cyl(.018, .012, M.dark, 0, 0, .600));
  const D = new THREE.Group(); q.add(D); K.drumCover = new THREE.Group(); D.add(K.drumCover);
  const plate = cyl(.1845, .003, M.shell, 0, 0, .0325, 'z', 96); { const rim = arcWall(.1825, .002, 0, 2 * Math.PI - .0001, .012, M.shell); rim.position.z = .020; K.drumCover.add(plate, rim); }
  D.add(cyl(.036, .055, M.alu, 0, 0, .0615), cyl(.050, .010, M.dark, 0, 0, .093), cyl(.0505, .004, M.accent, 0, 0, .086));
  K.pads = []; for (let k = 0; k < 8; k++) {
    const g = new THREE.Group(); g.rotation.z = -k * Math.PI / 4 - Math.PI / 2; D.add(g); g.add(box(.016, .026, .044, M.alu, 0, .126, .058), box(.010, .070, .006, M.dark, 0, .078, .046), box(.012, .018, .022, k % 2 ? M.dark : M.tray, 0, .062, .060), cyl(.0022, .016, M.steel, 0, .126, .088, 'z', 12));
    const p = new THREE.Group(); g.add(p); p.add(box(.056, .080, .0022, M.foam, 0, .126, .0243 + .0011), box(.050, .072, .0016, M.alu, 0, .126, .0243 + .0030), cyl(.0025, .040, M.steel, -.004, .126, .048, 'z', 12), cyl(.0025, .040, M.steel, .004, .126, .048, 'z', 12)); K.pads.push(p);
  }
  const sc = new THREE.Group(); sc.rotation.z = Math.PI / 8; const si = new THREE.Group(); sc.add(si); D.add(sc); const h = 95 * DEG; const w = arcWall(.1865, .002, -h, h, .021, M.smoke); w.position.z = .022; const lp = arcWall(.1865, .0022, -h, h, .003, M.accent); lp.position.z = .019; si.add(w, lp);
  for (const a of [-70, 0, 70]) { const x = .1915 * Math.cos(a * DEG), y = .1915 * Math.sin(a * DEG); sc.add(cyl(.0055, .050, M.alu, x, y, .068, 'z', 16)); const rod = cyl(.0022, .050, M.steel, x, y, .050, 'z', 12); si.add(rod); const br = box(.050, .010, .003, M.alu, .168 * Math.cos(a * DEG), .168 * Math.sin(a * DEG), .0365); br.rotation.z = a * DEG; sc.add(br); }
  Object.assign(K, { l1, l2, q, drum: D, shaft, scoop: si });
}
export function buildMachine(scene) {
  const K = {}; buildLoader(scene, K); buildRobot(scene, K);
  K.paddle = new THREE.Group(); K.paddle.position.set(.0715, DEALER_R, .00015); K.paddle.add(box(.063, .084, .0018, M.lid, -.0365, 0, -.0011)); scene.add(K.paddle);
  return K;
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
  return { renderer, scene, machine };
}
