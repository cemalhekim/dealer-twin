// Static scene and the moving parts. World units are metres, z is up, players sit on the +y side, the felt is z = 0.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const std = (color, rough = .5, metal = 0, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...o });
export const M = {
  alu: std(0xc4cad1, .35, .8), dark: std(0x2a2f37, .5, .4), accent: std(0xe8622c, .42, .1), steel: std(0xb8bec6, .25, 1), wood: std(0x3b2419, .5, .05), pit: std(0x0b0d10, .95, 0), body: std(0x1d2127, .8),
  guide: std(0xe8b23a, .4, .3, { side: THREE.DoubleSide, transparent: true, opacity: .30, depthWrite: false }), follower: std(0x23272e, .5, .1),
  glass: new THREE.MeshPhysicalMaterial({ color: 0x9fb4c4, roughness: .12, transparent: true, opacity: .28, side: THREE.DoubleSide, depthWrite: false }), motor: std(0x3f4753, .4, .6),
};
function box(w, d, h, mat, x = 0, y = 0, z = 0) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; }
function cyl(r, h, mat, x = 0, y = 0, z = 0, axis = 'z', seg = 32) {
  const g = new THREE.CylinderGeometry(r, r, h, seg); if (axis === 'z') g.rotateX(Math.PI / 2); if (axis === 'x') g.rotateZ(Math.PI / 2);
  const m = new THREE.Mesh(g, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
}
const B = { x0: -1.08, x1: 1.08, y0: -.02, y1: 1.06 };
const BELT = [.012, .195], BELT_D = .300;
function round(x0, x1, y0, y1, rb, rf) {      // back corners rb, front corners rf
  const s = new THREE.Shape(); s.moveTo(x0 + rb, y0); s.lineTo(x1 - rb, y0); s.absarc(x1 - rb, y0 + rb, rb, -Math.PI / 2, 0); s.lineTo(x1, y1 - rf); s.absarc(x1 - rf, y1 - rf, rf, 0, Math.PI / 2); s.lineTo(x0 + rf, y1); s.absarc(x0 + rf, y1 - rf, rf, Math.PI / 2, Math.PI); s.lineTo(x0, y0 + rb); s.absarc(x0 + rb, y0 + rb, rb, Math.PI, Math.PI * 1.5); return s;
}
const FELT = '#17324f', LINE = 'rgba(236,222,190,.8)';
function noise(g, w, h, n) { let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; for (let i = 0; i < n; i++) { g.fillStyle = rnd() > .5 ? 'rgba(255,255,255,.028)' : 'rgba(0,0,0,.045)'; g.fillRect(rnd() * w, rnd() * h, 3, 2); } }
function tex(c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
function feltTexture(G) {
  const S = 1300, c = document.createElement('canvas'); c.width = Math.round((B.x1 - B.x0) * S); c.height = Math.round((B.y1 - B.y0) * S);
  const g = c.getContext('2d'); g.fillStyle = FELT; g.fillRect(0, 0, c.width, c.height); noise(g, c.width, c.height, 90000);
  const X = x => (x - B.x0) * S, Y = y => (B.y1 - y) * S; g.strokeStyle = LINE; g.lineWidth = 3;
  const text = (t, x, y, size, col = LINE, font = 'Georgia,"Times New Roman",serif') => { g.save(); g.translate(X(x), Y(y)); g.rotate(Math.PI); g.fillStyle = col; g.font = `600 ${size * S}px ${font}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t, 0, 0); g.restore(); };
  const rr = (x0, x1, y0, y1, r) => { g.beginPath(); g.roundRect(X(x0), Y(y1), (x1 - x0) * S, (y1 - y0) * S, r * S); g.stroke(); };
  for (const [row, s, x, y] of G.exits) {
    const e = row === 'D' ? BELT_D : BELT[1]; g.lineWidth = row === 'B' ? 1.5 : 3; g.strokeStyle = row === 'B' ? 'rgba(236,222,190,.35)' : LINE; rr(x - .020, x + e + .006, y - .0515, y + .0515, .006);
    if (row === 'A') { g.lineWidth = 3; g.strokeStyle = LINE; g.beginPath(); g.arc(X(x + .09), Y(.775), .046 * S, 0, 7); g.stroke(); text(String(s + 1), x + .09, .885, .034, LINE, '"Segoe UI",system-ui,sans-serif'); }
  }
  text('BLACKJACK 3:2 ÖDER', .60, .385, .040); text('KRUPİYE 17’DE DURUR', .60, .330, .020, 'rgba(236,222,190,.65)');
  return tex(c);
}
function flat(shape) { const g = new THREE.ShapeGeometry(shape, 24), p = g.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[2 * i] = (p.getX(i) - B.x0) / (B.x1 - B.x0); uv[2 * i + 1] = (p.getY(i) - B.y0) / (B.y1 - B.y0); } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g; }
const hole = (x0, x1, y0, y1) => { const p = new THREE.Path(); p.moveTo(x0, y0); p.lineTo(x1, y0); p.lineTo(x1, y1); p.lineTo(x0, y1); p.closePath(); return p; };
const SH = [-.475, -.085, .095, .205];         // opening for the two magazines on their slide

function buildTable(scene, G) {
  const T = new THREE.Group(), under = new THREE.Group(); scene.add(T, under);
  const holes = () => [hole(...SH), ...G.exits.map(([r, , x, y]) => hole(x - .014, x + (r === 'D' ? BELT_D : BELT[1]), y - .0478, y + .0478))];
  const top = round(-1.02, 1.02, .04, 1.0, .05, .20); top.holes.push(...holes());
  const fm = new THREE.MeshStandardMaterial({ map: feltTexture(G), roughness: .95, transparent: true }); const felt = new THREE.Mesh(flat(top), fm); felt.position.z = -.0002; felt.receiveShadow = true; T.add(felt);
  const rail = round(-1.09, 1.09, -.03, 1.07, .09, .26); rail.holes.push(new THREE.Path(round(-1.015, 1.015, .045, .995, .05, .20).getPoints(24)));
  const rm = new THREE.Mesh(new THREE.ExtrudeGeometry(rail, { depth: .022, bevelEnabled: true, bevelSize: .012, bevelThickness: .012, bevelSegments: 5, curveSegments: 32 }), M.wood); rm.position.z = -.018; rm.castShadow = rm.receiveShadow = true; T.add(rm);
  const side = new THREE.Mesh(new THREE.ExtrudeGeometry(round(-1.0, 1.0, .06, .98, .05, .19), { depth: .26, bevelEnabled: false, curveSegments: 24 }), [new THREE.MeshBasicMaterial({ visible: false }), M.body]); side.position.z = -.275; T.add(side);
  const bottom = new THREE.Mesh(new THREE.ShapeGeometry(round(-1.0, 1.0, .06, .98, .05, .19), 24), std(0x1d2127, .8, 0, { side: THREE.DoubleSide })); bottom.position.z = -.275; T.add(bottom);
  const lids = new THREE.Group(); T.add(lids);
  // walls of the magazine pit, so nothing of the inside shows through the opening
  const [a, b, c, d] = SH, P = (w, h, x, y, z) => lids.add(box(w, h, .05, M.pit, x, y, z)); P(b - a, .002, (a + b) / 2, c, -.026); P(b - a, .002, (a + b) / 2, d, -.026); P(.002, d - c, a, (c + d) / 2, -.026); P(.002, d - c, b, (c + d) / 2, -.026);
  scene.add(cyl(.05, .52, M.body, -.55, .5, -.54), cyl(.05, .52, M.body, .55, .5, -.54), box(.12, .62, .03, M.body, -.55, .5, -.80), box(.12, .62, .03, M.body, .55, .5, -.80));
  // chips
  const cols = [0xc8413b, 0x2f8f63, 0x2b62c4, 0xe0a030, 0x7a4cc0], ch = new THREE.Group(); T.add(ch);
  G.exits.filter(e => e[0] === 'A').forEach(([, i, x]) => { for (let k = 0; k < 2 + (i * 5) % 4; k++) { const px = x + .09 + .0006 * ((k * 7) % 3 - 1); ch.add(cyl(.0195, .0033, std(cols[(i + (k >> 1)) % 5], .5), px, .775, .0017 + k * .0034), cyl(.0125, .0034, std(0xf1efe9, .6), px, .775, .00172 + k * .0034, 'z', 24)); } });
  return { T, felt, rail: rm, side, bottom, lids, chips: ch };
}
const ribbon = (pts, y, w, off) => {
  const v = [], ix = []; pts.forEach(([x, z, tx, tz], i) => { const px = x - tz * off, pz = z + tx * off; v.push(px, y - w, pz, px, y + w, pz); if (i) { const k = 2 * i; ix.push(k - 2, k - 1, k, k, k - 1, k + 1); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(ix); g.computeVertexNormals(); return new THREE.Mesh(g, M.guide);
};
function beltTexture() { const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'); g.fillStyle = '#1a3856'; g.fillRect(0, 0, 256, 128); noise(g, 256, 128, 500); g.fillStyle = 'rgba(0,0,0,.20)'; for (let i = 0; i < 256; i += 32) g.fillRect(i, 0, 2, 128); const t = tex(c); t.wrapS = THREE.RepeatWrapping; return t; }
function stackTexture() { const c = document.createElement('canvas'); c.width = 8; c.height = 512; const g = c.getContext('2d'); for (let i = 0; i < 512; i++) { const v = 205 + ((i * 7919) % 45); g.fillStyle = i % 4 ? `rgb(${v},${v},${v - 6})` : '#8a8a86'; g.fillRect(0, i, 8, 1); } return tex(c); }

export function buildMachine(scene, G) {
  const K = { belts: [], gates: {}, zoneOf: [] }, u = new THREE.Group(); scene.add(u); K.under = u; const z = G.z0, xh = G.xh;
  const lane = (x0, x1, y0, y1) => { const w = x1 - x0, d = y1 - y0; for (const s of [-1, 1]) { const m = box(w, d, .0008, M.guide, (x0 + x1) / 2, (y0 + y1) / 2, z + s * .0015); m.castShadow = false; u.add(m); } };
  lane(xh - 3 * G.pitch - .07, xh + 3 * G.pitch + .05, G.ya - .045, G.ya + .045); lane(xh - 3 * G.pitch - .07, xh + 3 * G.pitch + .05, G.yb - .045, G.yb + .045); lane(-.34, -.18, G.yd - .045, G.yd + .045);
  for (const [a, b] of [[.20, G.yd - .045], [G.yd + .045, G.yb - .045], [G.yb + .045, G.ya - .045], [G.ya + .045, .80]]) lane(xh - .033, xh + .033, a, b);
  for (const [row, s, x, y] of G.exits) {
    const xs = xh + (row === 'D' ? 0 : s - 3) * G.pitch + G.split, pts = G.ramp.map(([a, b, c, d]) => [a + xs, b, c, d]); u.add(ribbon(pts, y, .045, G.gap), ribbon(pts, y, .045, -G.gap));
    const f = new THREE.Group(); f.position.set(xs + .030, y, z + .0068); const pl = box(.030, .088, .0014, M.accent, -.015, 0, 0); f.add(pl); u.add(f); K.gates[row + s] = f;
    if (row === 'D') f.visible = false;
    // drive shaft and motor of the ramp zone
    const mx = xs + (row === 'D' ? .165 : .030); u.add(cyl(.018, .062, M.motor, mx, y, z - .045, 'y'), cyl(.004, .07, M.steel, mx, y, z - .045, 'y', 12));
    // belt, hood over the exit nip
    const e = row === 'D' ? BELT_D : BELT[1], t = beltTexture(); t.repeat.set((e - BELT[0]) / .10, 1); const bm = new THREE.Mesh(new THREE.PlaneGeometry(e - BELT[0], .095), new THREE.MeshStandardMaterial({ map: t, roughness: .95 })); bm.position.set(x + (e + BELT[0]) / 2, y, 0); bm.receiveShadow = true; scene.add(bm); K.belts.push({ t, k: 1 / .10 });
    u.add(cyl(.006, .09, M.dark, x + BELT[0] + .006, y, -.0065, 'y', 20), cyl(.006, .09, M.dark, x + e - .006, y, -.0065, 'y', 20), box(e - BELT[0] - .012, .092, .001, M.body, x + (e + BELT[0]) / 2, y, -.0125), cyl(.0125, .034, M.motor, x + e - .035, y, -.030, 'y'));
    const hd = new THREE.Group(); hd.add(box(.046, .101, .0015, M.dark, x + .001, y, .0145), box(.0015, .101, .015, M.dark, x - .0215, y, .0075), box(.046, .0015, .015, M.dark, x + .001, y - .0498, .0075), box(.046, .0015, .015, M.dark, x + .001, y + .0498, .0075), box(.0012, .098, .003, M.accent, x + .0238, y, .0140)); scene.add(hd); if (row === 'D') { const pl = box(.0207, .092, .001, M.dark, x + .022, y, .0074); pl.rotation.y = Math.atan2(.0038, .020); hd.add(pl); }
  }
  u.add(ribbon(G.loop.map(p => p), G.yd, .045, G.gapl), ribbon(G.loop.map(p => p), G.yd, .045, -G.gapl));
  for (const sd of [-1, 1]) { const m = box(.27, .0012, .128, M.guide, -.24, G.yd + sd * .0458, -.118); m.castShadow = false; u.add(m); }      // side plates of the loop
  // lead-in at the top of the slot sides: opens by 4 mm and centres a card that lies askew
  for (const [y, x0, x1] of [[G.ya, -1.035, -.290], [G.ya, -.190, .56], [G.yb, -1.035, -.290], [G.yb, -.190, .56]]) for (const sd of [-1, 1]) { const m = box(x1 - x0, .001, .0122, M.guide, (x0 + x1) / 2, y + sd * .0472, -.0122); m.rotation.x = -sd * .335; m.castShadow = false; u.add(m); }
  // zone motors under the lanes and the trunk
  G.zones.forEach((q, i) => { const w = G.wheels.filter(a => a[6] === i); if (q[0] === 'R' || !w.length) return; const m = a => w.reduce((s, p) => s + p[a], 0) / w.length; if (q[0] === 'T') u.add(cyl(.020, .055, M.motor, xh + (+q[1][1] > 1 ? .135 : .075), m(1), z - (q[1] === 'T0' ? .095 : .055), 'x')); else if (q[1] === 'loop') u.add(cyl(.020, .06, M.motor, m(0), G.yd, m(2) + .01, 'y')); else u.add(cyl(.020, .06, M.motor, q[0] === 'D' ? -.385 : m(0) - .035, m(1), q[0] === 'D' ? z - .02 - .05 * (q[1] === 'Dl') : z - .055, 'y')); });
  // wheels
  const c = document.createElement('canvas'); c.width = 64; c.height = 8; const cg = c.getContext('2d'); cg.fillStyle = '#3a4048'; cg.fillRect(0, 0, 64, 8); cg.fillStyle = '#e8622c'; cg.fillRect(0, 0, 9, 8); cg.fillRect(32, 0, 9, 8);
  const wm = new THREE.MeshStandardMaterial({ map: tex(c), roughness: .8 }), W = [];
  for (const [x, y, zz, tx, ty, tz, zi] of G.wheels) for (const s of [-1, 1]) for (const o of [-1, 1]) W.push(Math.abs(ty) > .5 ? { p: [x + .018 * o, y, zz + s * .0085], ax: 'x', s: -s, zi, r: .008 } : { p: [x - tz * s * .0085, y + .026 * o, zz + tx * s * .0085], ax: 'y', s: -s, zi, r: .008 });
  const E = []; const a8 = 8 * Math.PI / 180; for (const [, , x, y, zi] of G.exits) for (const [s, r] of [[-1, .005], [1, .006]]) for (const o of [-1, 1]) E.push({ p: [x - Math.sin(a8) * s * r, y + .026 * o, .0005 + Math.cos(a8) * s * r], ax: 'y', s: -s, zi, r });
  const inst = (L, r, w) => { const g = new THREE.CylinderGeometry(r, r, w, 20), m = new THREE.InstancedMesh(g, wm, L.length); m.frustumCulled = false; return m; };
  K.W = W; K.wm = inst(W, .008, .007); u.add(K.wm); K.E = E; K.em = inst(E, .0055, .012); scene.add(K.em);
  // two magazines on one slide
  const car = new THREE.Group(); scene.add(car); K.car = car; K.stacks = [];
  for (const o of [0, -.115]) {
    const g = new THREE.Group(); g.position.set(xh + o, G.yshoe, z - .0005); const st = new THREE.Mesh(new THREE.BoxGeometry(.063, .088, 1), new THREE.MeshStandardMaterial({ map: stackTexture(), roughness: .8 })); st.castShadow = true; g.add(st);
    const fo = box(.0625, .0875, .010, M.follower); g.add(fo); const sh = new THREE.Mesh(new THREE.BoxGeometry(.070, .095, .150), M.glass); sh.position.z = .075; g.add(sh, new THREE.LineSegments(new THREE.EdgesGeometry(sh.geometry), new THREE.LineBasicMaterial({ color: 0x7f93a3 })).translateZ(.075));
    g.add(box(.070, .0016, .052, M.dark, 0, .0472, .026), box(.074, .099, .004, M.accent, 0, 0, .152)); car.add(g); K.stacks.push({ st, fo });
  }
  const fd = new THREE.Group(); u.add(fd); K.feed = fd;
  fd.add(box(.40, .012, .010, M.alu, -.28, .118, z - .035), box(.40, .012, .010, M.alu, -.28, .182, z - .035), cyl(.020, .05, M.motor, -.50, .15, z - .035, 'x')); const pr = cyl(.010, .040, M.dark, xh, .166, z - .0115, 'x'); fd.add(pr);
  fd.add(box(.030, .030, .036, M.alu, xh - .052, .222, z + .022), cyl(.007, .012, M.steel, xh - .034, .222, z + .022, 'x', 20), box(.024, .012, .030, std(0x2b62c4, .4), xh + .048, .222, z + .010));      // reader and double sheet sensor beside the trunk
  // discard box
  const D = new THREE.Group(); D.position.set(xh, G.ydisc, 0); for (const s of [-1, 1]) D.add(box(.003, .094, .145, M.glass, s * .036, 0, -.125), box(.072, .003, .145, M.glass, 0, s * .0475, -.125)); K.floor = box(.068, .090, .004, M.dark, 0, 0, -.063); D.add(K.floor); u.add(D);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), q0 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -Math.PI / 2), ax = { x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0) }, one = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3(), sc = new THREE.Vector3();
  const turn = (L, mesh, roll, base) => { L.forEach((w, i) => { q.setFromAxisAngle(ax[w.ax], (w.ax === 'x' ? -1 : 1) * w.s * -(roll[w.zi] / w.r) % (2 * Math.PI)); if (w.ax === 'x') q.multiply(q0); const k = w.r / base; m4.compose(p.set(...w.p), q, sc.set(k, 1, k)); mesh.setMatrixAt(i, m4); }); mesh.instanceMatrix.needsUpdate = true; };
  K.spin = roll => { turn(W, K.wm, roll, .008); turn(E, K.em, roll, .0055); };
  K.stack = (i, n) => { const h = Math.max(.0003, n * .0003), s = K.stacks[i]; s.st.scale.z = h; s.st.position.z = h / 2; s.fo.position.z = h + .005; };
  return K;
}

export function buildWorld(canvas, G) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x11151b); scene.fog = new THREE.Fog(0x11151b, 4, 9);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .42;
  const key = new THREE.DirectionalLight(0xfff1de, 2.3); key.position.set(-1.0, 1.6, 2.6); key.target.position.set(0, .5, 0); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 4; key.shadow.bias = -.0002; key.shadow.normalBias = .0006;
  Object.assign(key.shadow.camera, { left: -1.2, right: 1.2, top: 1.0, bottom: -1.0, near: .5, far: 6 }); scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(0xa9c8ff, .7); rim.position.set(1.6, -1.2, 1.4); scene.add(rim); const low = new THREE.DirectionalLight(0xffffff, 0); low.position.set(-.6, 1.6, -.9); scene.add(low);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(7, 64), std(0x171b21, .85)); floor.position.z = -.815; floor.receiveShadow = true; scene.add(floor);
  const table = buildTable(scene, G), K = buildMachine(scene, G); K.table = table;
  K.xray = (v, back) => { table.felt.material.opacity = v ? .10 : 1; table.felt.material.depthWrite = !v; table.felt.castShadow = false; table.rail.visible = table.side.visible = table.bottom.visible = table.lids.visible = table.chips.visible = !v; K.under.visible = v; low.intensity = v ? 1.6 : 0; low.position.y = back ? -1.6 : 1.6; K.belts.forEach(b => { }); };
  return { renderer, scene, machine: K };
}
