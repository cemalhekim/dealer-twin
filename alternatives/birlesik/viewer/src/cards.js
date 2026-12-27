// Playing cards as bending strips driven by the recorded hinge angles.
import * as THREE from 'three';
const SUIT = { h: '♥', d: '♦', c: '♣', s: '♠' };
const PIPS = { A: [[.5, .5]], 2: [[.5, .2], [.5, .8]], 3: [[.5, .2], [.5, .5], [.5, .8]], 4: [[.3, .2], [.7, .2], [.3, .8], [.7, .8]] };
PIPS[5] = [...PIPS[4], [.5, .5]]; PIPS[6] = [...PIPS[4], [.3, .5], [.7, .5]]; PIPS[7] = [...PIPS[6], [.5, .35]]; PIPS[8] = [...PIPS[7], [.5, .65]];
PIPS[9] = [[.3, .2], [.7, .2], [.3, .4], [.7, .4], [.3, .6], [.7, .6], [.3, .8], [.7, .8], [.5, .5]]; PIPS.T = [...PIPS[9].slice(0, 8), [.5, .3], [.5, .7]];
const CW = 252, CH = 352, cache = {};
function tex(draw) {
  const c = document.createElement('canvas'); c.width = CW; c.height = CH; const g = c.getContext('2d');
  g.beginPath(); g.roundRect(0, 0, CW, CH, 14); g.clip(); draw(g);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
function face(id) {
  return cache[id] ??= tex(g => {
    const r = id[0], s = SUIT[id[1]], red = 'hd'.includes(id[1]); g.fillStyle = '#fbfaf6'; g.fillRect(0, 0, CW, CH); g.fillStyle = red ? '#c5262d' : '#15181c'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const idx = () => { g.font = '700 50px Georgia,serif'; g.fillText(r === 'T' ? '10' : r, 32, 36); g.font = '40px "DejaVu Sans","Segoe UI Symbol",serif'; g.fillText(s, 32, 80); };
    idx(); g.save(); g.translate(CW, CH); g.rotate(Math.PI); idx(); g.restore();
    if ('JQK'.includes(r)) { g.strokeStyle = g.fillStyle; g.lineWidth = 3; g.strokeRect(62, 40, CW - 124, CH - 80); g.globalAlpha = .1; g.fillRect(62, 40, CW - 124, CH - 80); g.globalAlpha = 1; g.font = '700 130px Georgia,serif'; g.fillText(r, CW / 2, CH / 2 - 34); g.font = '84px "DejaVu Sans","Segoe UI Symbol",serif'; g.fillText(s, CW / 2, CH / 2 + 74); }
    else for (const [x, y] of PIPS[r]) { g.save(); g.translate(x * CW, (.08 + .84 * y) * CH); if (y > .5) g.rotate(Math.PI); g.font = `${r === 'A' ? 130 : 58}px "DejaVu Sans","Segoe UI Symbol",serif`; g.fillText(s, 0, 0); g.restore(); }
    g.strokeStyle = '#c9c7bf'; g.lineWidth = 3; g.beginPath(); g.roundRect(1, 1, CW - 2, CH - 2, 14); g.stroke();
  });
}
const back = () => cache.back ??= tex(g => {
  g.fillStyle = '#fbfaf6'; g.fillRect(0, 0, CW, CH); g.fillStyle = '#a3271f'; g.fillRect(14, 14, CW - 28, CH - 28); g.strokeStyle = 'rgba(255,240,225,.55)'; g.lineWidth = 2; g.save(); g.beginPath(); g.rect(14, 14, CW - 28, CH - 28); g.clip();
  for (let i = -CH; i < CW + CH; i += 18) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i + CH, CH); g.moveTo(i, CH); g.lineTo(i + CH, 0); g.stroke(); } g.restore();
});
const N = 7, WID = .063, LEN = .088, H = .00015;
export class Card {
  constructor(rec) {
    this.id = rec.id; this.f = rec.f; this.q = rec.q;
    this.pos = new Float32Array((N + 1) * 4 * 3); this.nor = new Float32Array(this.pos.length);
    const uv = [], ia = [], ib = [];
    for (const m of [0, 1]) for (let j = 0; j <= N; j++) for (const y of [0, 1]) uv.push(m ? 1 - j / N : j / N, y);
    const o = 2 * (N + 1);
    for (let j = 0; j < N; j++) { const a = 2 * j; ia.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); ib.push(o + a, o + a + 1, o + a + 2, o + a + 1, o + a + 3, o + a + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex([...ia, ...ib]); g.addGroup(0, ia.length, 0); g.addGroup(ia.length, ib.length, 1);
    const mt = map => new THREE.MeshStandardMaterial({ map, roughness: .45, alphaTest: .5, side: THREE.FrontSide, shadowSide: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(g, [mt(face(rec.id)), mt(back())]); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true;
  }
  set(x) {                                       // x: frame number with a fraction
    const f = this.f, n = f.length; if (!n || x < f[0]) { this.mesh.visible = false; return; }
    this.mesh.visible = true;
    let a = 0, b = n - 1; while (a < b) { const m = (a + b + 1) >> 1; if (f[m] <= x) a = m; else b = m - 1; }
    const c = Math.min(a + 1, n - 1); let u = c > a ? (x - f[a]) / (f[c] - f[a]) : 0;
    const Q = this.q, A = a * 13, C = c * 13;
    if (Math.abs(Q[A] - Q[C]) + Math.abs(Q[A + 1] - Q[C + 1]) + Math.abs(Q[A + 2] - Q[C + 2]) > 3000) u = 0;
    const L = k => Q[A + k] + (Q[C + k] - Q[A + k]) * u;
    let s = 0; for (let k = 3; k < 7; k++) s += Q[A + k] * Q[C + k]; s = s < 0 ? -1 : 1;
    const qq = k => Q[A + k] * (1 - u) + s * Q[C + k] * u;
    let w = qq(3), i = qq(4), j = qq(5), k = qq(6); const nn = Math.hypot(w, i, j, k); w /= nn; i /= nn; j /= nn; k /= nn;
    const ex = [1 - 2 * (j * j + k * k), 2 * (i * j + w * k), 2 * (i * k - w * j)], ey = [2 * (i * j - w * k), 1 - 2 * (i * i + k * k), 2 * (j * k + w * i)], ez = [2 * (i * k + w * j), 2 * (j * k - w * i), 1 - 2 * (i * i + j * j)];
    const px = L(0) / 20000, py = L(1) / 20000, pz = L(2) / 20000, l = WID / N; let th = 0, X = -l / 2, Z = 0; const o = 2 * (N + 1);
    for (let m = 0; m <= N; m++) {
      let tn = th; if (m > 0) { X += l * Math.cos(th); Z -= l * Math.sin(th); if (m < N) tn = th + L(6 + m) / 10000; }
      const av = m === 0 || m === N ? th : (th + tn) / 2, sx = Math.sin(av), cx = Math.cos(av);
      const nx = ex[0] * sx + ez[0] * cx, ny = ex[1] * sx + ez[1] * cx, nz = ex[2] * sx + ez[2] * cx;
      for (const y of [0, 1]) { const Y = (y - .5) * LEN; for (const d of [0, 1]) { const v = 3 * ((d ? o : 0) + 2 * m + y), h = d ? -H : H;
        this.pos[v] = px + ex[0] * X + ey[0] * Y + ez[0] * Z + nx * h; this.pos[v + 1] = py + ex[1] * X + ey[1] * Y + ez[1] * Z + ny * h; this.pos[v + 2] = pz + ex[2] * X + ey[2] * Y + ez[2] * Z + nz * h;
        const sg = d ? -1 : 1; this.nor[v] = nx * sg; this.nor[v + 1] = ny * sg; this.nor[v + 2] = nz * sg; } }
      th = tn;
    }
    this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.attributes.normal.needsUpdate = true;
    this.cx = px; this.cy = py;
  }
}
