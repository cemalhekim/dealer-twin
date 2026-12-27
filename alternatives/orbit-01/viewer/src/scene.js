// Static scene and the moving machine. World units are metres, z is up, players sit on the +y side.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

export const DEG = Math.PI / 180;
export const SEATS = [-69, -46, -23, 0, 23, 46, 69];
const SEAT_R = 0.64, DEALER_R = 0.40, SLOT = 85 * DEG;
const T0 = -0.030, ZB = 0.052, RB = 0.040, BEND = 70 * DEG, W = 0.092;      // channel, same numbers as orbit/params.py
export const pol = (r, a, z = 0) => new THREE.Vector3(r * Math.sin(a), r * Math.cos(a), z);
const inArm = (t, r, a) => new THREE.Vector2(t * Math.cos(a) + r * Math.sin(a), -t * Math.sin(a) + r * Math.cos(a));

const std = (color, rough = .5, metal = 0, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...o });
export const M = {
  alu: std(0xd9dde2, .32, .85), dark: std(0x23272e, .45, .5), white: std(0xf1efe9, .38, .05), accent: std(0xe8622c, .42, .1),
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
  const g = c.getContext('2d'); g.fillStyle = '#17324f'; g.fillRect(0, 0, c.width, c.height);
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
  const top = outline(.97, .60), hole = rectHole(.118, .253, .335, .80, SLOT); top.holes.push(hole);
  const felt = new THREE.Mesh(uvFlat(new THREE.ShapeGeometry(top, 48)), new THREE.MeshStandardMaterial({ map: feltTexture(), roughness: .95 }));
  felt.position.z = -.0002; felt.receiveShadow = true; scene.add(felt);
  const rail = outline(1.045, .665); rail.holes.push(new THREE.Path(outline(.965, .595).getPoints()));
  const rm = new THREE.Mesh(new THREE.ExtrudeGeometry(rail, { depth: .022, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 5, curveSegments: 48 }), M.wood);
  rm.position.z = -.018; rm.castShadow = rm.receiveShadow = true; scene.add(rm);
  const body = outline(.95, .58); body.holes.push(rectHole(.112, .259, .325, .81, SLOT));
  const bm = new THREE.Mesh(new THREE.ExtrudeGeometry(body, { depth: .16, bevelEnabled: false, curveSegments: 32 }), std(0x1d2127, .8)); bm.position.z = -.185; scene.add(bm);
  scene.add(cyl(.16, .62, std(0x1d2127, .7), 0, .1, -.49), cyl(.42, .03, std(0x15181d, .7), 0, .1, -.80, 'z', 64));
  // discard bin under the slot
  const bin = new THREE.Group(); bin.rotation.z = -SLOT;
  bin.add(box(.147, .485, .004, M.pit, .186, .567, -.172), box(.003, .475, .165, M.pit, .2545, .567, -.0855), box(.003, .475, .165, M.pit, .1165, .567, -.0855),
    box(.137, .003, .165, M.pit, .186, .334, -.0855), box(.137, .003, .165, M.pit, .186, .801, -.0855));
  const edge = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(.135, .465)), new THREE.LineBasicMaterial({ color: 0xe8622c })); edge.position.set(.1855, .5675, .0006); bin.add(edge);
  bin.traverse(o => { o.castShadow = false; }); scene.add(bin);
  // chips
  const cols = [0xc8413b, 0x2f8f63, 0x2b62c4, 0xe0a030, 0x7a4cc0];
  SEATS.forEach((d, i) => { const p = pol(.835, d * DEG); for (let k = 0; k < 2 + (i * 5) % 4; k++) { const c = cyl(.0195, .0033, std(cols[(i + (k >> 1)) % 5], .5), p.x + .0006 * ((k * 7) % 3 - 1), p.y, .0017 + k * .0034, 'z', 32); scene.add(c); const e = cyl(.0125, .0034, std(0xf1efe9, .6), p.x + .0006 * ((k * 7) % 3 - 1), p.y, .00172 + k * .0034, 'z', 24); scene.add(e); } });
  // pocket of the turning plate, two shoe docks
  const pk = new THREE.Mesh(new THREE.PlaneGeometry(.067, .088), M.pit); pk.position.set(-.0365, DEALER_R, -.0001); scene.add(pk);
  for (const a of [-130, -158]) {
    const g = new THREE.Group(); g.rotation.z = -a * DEG;                                // post stands inside the path of the blade, the shoe hangs on a dovetail
    g.add(box(.050, .035, .135, M.dark, .030, .3175, .0675), box(.050, .112, .050, M.dark, .030, .391, .110), box(.044, .006, .044, M.accent, .030, .4495, .112));
    scene.add(g);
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

// ---------- arm ----------
function arcWall(R, a0, a1, h, mat) {
  const s = new THREE.Shape(), n = 40, d = .0015;
  for (let i = 0; i <= n; i++) { const u = a0 + (a1 - a0) * i / n; s[i ? 'lineTo' : 'moveTo']((R + d) * Math.sin(u), (R + d) * Math.cos(u)); }
  for (let i = n; i >= 0; i--) { const u = a0 + (a1 - a0) * i / n; s.lineTo((R - d) * Math.sin(u), (R - d) * Math.cos(u)); }
  const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false }), mat); m.castShadow = true; return m;
}
export function buildMachine(scene) {
  scene.add(cyl(.112, .010, M.dark, 0, 0, .005, 'z', 64), cyl(.100, .105, M.alu, 0, 0, .0625, 'z', 64), cyl(.1005, .012, M.accent, 0, 0, .075, 'z', 64));
  const arm = new THREE.Group(); scene.add(arm);
  arm.add(cyl(.085, .045, M.dark, 0, 0, .139, 'z', 64));
  const sh = new THREE.Shape(); [[-.042, -.12], [.042, -.12], [.026, .80], [-.026, .80]].forEach(([a, b], i) => sh[i ? 'lineTo' : 'moveTo'](a, b)); sh.closePath();
  const bg = new THREE.ExtrudeGeometry(sh, { depth: .046, bevelEnabled: true, bevelSize: .003, bevelThickness: .003, bevelSegments: 3 });
  const beam = new THREE.Mesh(bg, M.white); beam.position.z = .194; beam.castShadow = true; arm.add(beam);
  arm.add(cyl(.05, .03, M.dark, 0, 0, .177, 'z', 48));
  arm.add(box(.010, .60, .006, M.steel, -.014, .49, .189), box(.010, .60, .006, M.steel, .014, .49, .189));
  const label = document.createElement('canvas'); label.width = 768; label.height = 96; const lg = label.getContext('2d'); lg.fillStyle = '#23272e'; lg.font = '700 66px "Segoe UI",system-ui,sans-serif'; lg.textBaseline = 'middle'; lg.fillText('ORBIT 01', 20, 50); lg.fillStyle = '#e8622c'; lg.fillRect(330, 44, 400, 12);
  const lt = new THREE.CanvasTexture(label); lt.colorSpace = THREE.SRGBColorSpace; const lm = new THREE.Mesh(new THREE.PlaneGeometry(.26, .0325), new THREE.MeshStandardMaterial({ map: lt, transparent: true, roughness: .5 })); lm.position.set(0, .42, .2437); lm.rotation.z = -Math.PI / 2; arm.add(lm);
  const carriage = new THREE.Group(); arm.add(carriage); carriage.add(box(.07, .085, .014, M.dark, 0, 0, .179));
  const head = new THREE.Group(); carriage.add(head); const h = buildHead(); head.add(h.g);
  const shoe = buildShoe(1); shoe.position.set(.030, 0, .112); head.add(shoe);
  const finger = new THREE.Group(); finger.add(cyl(.004, .11, M.steel, 0, 0, .072, 'z', 16), box(.012, .054, .008, M.dark, 0, 0, .016)); for (const y of [-.022, .022]) { const b = new THREE.Mesh(new THREE.SphereGeometry(.006, 20, 14), M.accent); b.position.set(0, y, .006); finger.add(b); }
  finger.add(box(.040, .012, .010, M.dark, .018, 0, .125)); finger.position.x = -.105; finger.visible = false; head.add(finger);
  // sweep blade with its two curved side walls
  const blade = new THREE.Group(); arm.add(blade); blade.add(box(.003, .380, .025, M.accent, .118, .52, .0125));
  const as = R => Math.asin(.118 / R); blade.add(arcWall(.7245, as(.7245), Math.asin(.458 / .7245), .025, M.clear), arcWall(.350, as(.350), as(.350) + .34 / .53, .025, M.clear));
  blade.add(cyl(.0035, .19, M.steel, .118, .60, .115), cyl(.0035, .19, M.steel, .118, .69, .115));
  arm.add(box(.110, .022, .010, M.dark, .068, .60, .199), box(.110, .022, .010, M.dark, .068, .69, .199), box(.022, .13, .024, M.dark, .118, .645, .205));
  // turning plate
  const paddle = new THREE.Group(); paddle.position.set(0, DEALER_R, 0); paddle.add(box(.063, .084, .002, M.dark, -.0365, 0, -.00095));
  for (const [x, y] of [[-.055, -.028], [-.055, .028], [-.018, -.028], [-.018, .028], [-.0365, 0]]) { const c = cyl(.007, .0003, M.accent, x, y, .0002, 'z', 24); c.castShadow = false; paddle.add(c); } scene.add(paddle);
  return { arm, carriage, head, shoe, finger, blade, paddle, shell: h.shell, rollers: h.rollers, flap: h.flap };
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
