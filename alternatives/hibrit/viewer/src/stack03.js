import * as T from "three";
const X = 842,
  Y = -228,
  Z = -115,
  P = 0.3,
  park = [842, -360, -68, 0],
  pi = Math.PI;
const ease = (u) => u * u * u * (10 + u * (-15 + 6 * u));
const mix = (a, b, u) => a.map((v, i) => v + (b[i] - v) * u);
const target = [X, Y, Z, 0];
export function schedule(steps, start) {
  let t = start,
    prev = park;
  return steps.map((step, n) => {
    const { x, y, z, yaw, flip } = step;
    const pos = [x, y, z, yaw],
      high = [x, y, -68, yaw],
      above = [X, Y, -68, 0];
    const moves = [];
    function go(label, d, end = prev) {
      moves.push({ label, t, d, from: prev, to: end });
      prev = end;
      t += d;
    }
    function move(label, end) {
      const d = Math.hypot(end[0] - prev[0], end[1] - prev[1]);
      const a = Math.abs(end[3] - prev[3]);
      go(
        label,
        Math.max(
          0.18,
          (1.875 * d) / 1900,
          Math.sqrt((5.78 * d) / 16500),
          (1.875 * a) / 15,
          Math.sqrt((5.78 * a) / 110),
        ),
        end,
      );
    }
    const begin = t;
    move("Kartı bul", high);
    go("Vakum uçları iniyor", 0.235, pos);
    go("Tek kart kontrolü", 0.065);
    const lift = t;
    go("Kaldır", 0.235, high);
    const transfer = t;
    move("Hizala", above);
    const lower = t;
    go("Kasete indir", 0.145, target);
    const clamp = t;
    go(flip ? "Kenarları tut" : "Vakumu bırak", 0.06);
    const release = t;
    go("Başlığı çek", 0.145, above);
    const turn = t;
    if (flip) go("Ters kartı çevir", 0.32);
    const rise = t;
    if (flip) {
      go("Desteyi yükselt", 0.15);
      go("Çeneleri aç", 0.055);
    }
    const stacked = t;
    go("Tabanı indir", 0.055);
    if (n === steps.length - 1) move("Park et", park);
    return {
      ...step,
      n,
      begin,
      lift,
      transfer,
      lower,
      clamp,
      release,
      turn,
      rise,
      stacked,
      end: t,
      moves,
    };
  });
}
const ramp = (t, a, b) => ease(Math.max(0, Math.min(1, (t - a) / (b - a))));
export function state(jobs, t) {
  const j = jobs.find((q) => q.end > t) ?? jobs.at(-1),
    m = j.moves.find((a) => t < a.t + a.d) ?? j.moves.at(-1);
  const pos = mix(m.from, m.to, ramp(t, m.t, m.t + m.d));
  const phase =
    t < jobs[0].begin ? "Beklemede" : t >= j.end ? "Tek sütun hazır" : m.label;
  const turn = j.flip ? pi * ramp(t, j.turn, j.rise) : 0;
  const grip = j.flip
    ? ramp(t, j.clamp, j.release) - ramp(t, j.rise + 0.15, j.stacked)
    : 0;
  const drop = j.flip
    ? 39 * (ramp(t, j.begin, j.lift) - ramp(t, j.rise, j.rise + 0.15))
    : 0;
  const base =
    Z - 0.15 - j.n * P - drop - P * ramp(t, j.stacked, j.stacked + 0.055);
  const count = j.n + Number(t >= j.stacked);
  return { j, pos, phase, turn, grip, base, count };
}
export function attach(scene, { box, cyl, M, std }) {
  const root = new T.Group();
  scene.add(root);
  root.scale.setScalar(0.001);
  const group = (parent, x = 0, y = 0, z = 0) => {
    const a = new T.Group();
    a.position.set(x, y, z);
    parent.add(a);
    return a;
  };
  const copper = std(0xffad48, 0.33, 0.4),
    ink = std(0x263744, 0.36, 0.55);
  const bridge = group(root),
    head = group(bridge),
    nozzle = group(head),
    station = group(root, X, Y, Z),
    rotor = group(station),
    bed = group(root, X, Y);
  // Rim rails, bridge and pickup slide
  for (const y of [-463]) {
    root.add(
      box(660, 10, 9, ink, 584, y, 6),
      box(660, 4, 3, M.steel, 584, y, 12),
    );
    bridge.add(
      box(32, 18, 14, M.dark, 0, y, 20),
      box(17, 12, 2, M.accent, 0, y, 28),
    );
  }
  bridge.add(
    box(18, 465, 18, M.alu, 0, -236, 22),
    box(5, 460, 2, M.dark, 0, -236, 32),
  );
  head.add(
    box(29, 31, 26, ink, 0, 0, 22),
    box(23, 24, 4, M.accent, 0, 0, 37),
    cyl(8, 28, M.steel, 0, 0, 0),
  );
  const stem = cyl(4, 1, M.steel);
  head.add(stem);
  nozzle.add(cyl(9, 12, ink, 0, 0, 20), box(11, 34, 6, M.alu, 0, 0, 11));
  for (const y of [-12, 12])
    nozzle.add(cyl(2.5, 6, copper, 0, y, 6), cyl(4, 3, M.rubber, 0, y, 1.65));
  // Clear magazine with paired end clamps, rotating around the long axis.
  for (const d of [-1, 1]) {
    root.add(
      box(3, 96, 55, M.clear, X + d * 35, Y, -182.5),
      box(3, 96, 2, M.accent, X + d * 35, Y, -154),
    );
    root.add(box(68, 3, 55, M.clear, X, Y + d * 47, -182.5));
    root.add(
      box(16, 16, 95, ink, X, Y + d * 66, -162.5),
      cyl(11, 20, M.dark, X, Y + d * 66, Z, "y"),
      cyl(6, 14, M.steel, X, Y + d * 53, Z, "y"),
    );
  }
  const jaws = [];
  for (const d of [-1, 1]) {
    const jaw = group(rotor, 0, d * 45, 0);
    jaws.push(jaw);
    jaw.add(
      box(30, 4, 7, copper, 0, d * 2, 0),
      box(25, 1.2, 3, M.rubber, 0, -d * 0.6, 0),
    );
  }
  bed.add(box(66, 90, 3, M.accent, 0, 0, -1.5));
  const piston = cyl(10, 1, M.steel, X, Y);
  root.add(piston);
  // Four registration posts outside the 63 x 88 mm footprint and flip envelope
  for (const d of [-1, 1])
    for (const e of [-1, 1])
      root.add(box(3, 6, 98, M.clear, X + 35 * d, Y + 40 * e, -161));
  const edges = box(62.85, 87.85, 1, M.white, X, Y);
  root.add(edges);
  return function render(S, t) {
    const jobs = S.jobs;
    const st = jobs
      ? state(jobs, t)
      : { pos: park, turn: 0, grip: 0, base: Z - 0.15, count: 0 };
    const [x, y, z, a] = st.pos;
    bridge.position.x = x;
    head.position.y = y;
    nozzle.position.z = z;
    nozzle.rotation.z = a;
    stem.scale.z = -z - 20;
    stem.position.z = z / 2 + 10;
    rotor.rotation.y = -st.turn;
    jaws.forEach((g, i) => (g.position.y = (i * 2 - 1) * (49 - 3.8 * st.grip)));
    bed.position.z = st.base;
    piston.scale.z = 207 + st.base;
    piston.position.z = (st.base - 213) / 2;
    edges.visible = st.count > 0;
    edges.scale.z = st.count * P - 0.03;
    edges.position.z = st.base + (st.count * P) / 2;
    if (!jobs || t < jobs[0].begin) return null;
    for (const q of jobs) {
      if (t < q.lift) break;
      const card = S.cards[q.i],
        done = t >= q.stacked;
      const carried = t < q.release;
      const xx = carried ? x : X,
        yy = carried ? y : Y,
        zz = done ? st.base + (q.n + 0.5) * P : carried ? z : Z;
      const angle = carried ? a : 0,
        tilt = done || !q.flip ? 0 : pi - st.turn;
      const ca = Math.cos(angle),
        sa = Math.sin(angle),
        ct = Math.cos(tilt),
        sn = Math.sin(tilt);
      const blend = ramp(t, q.lift, q.lift + 0.05);
      for (let v = 0; v < 32; v++) {
        const back = v >= 16,
          side = back ? -1 : 1,
          dx = (Math.floor((v % 16) / 2) - 3.5) * 9,
          dy = ((v % 2) - 0.5) * 88;
        const u = ct * dx + sn * 0.15 * side;
        const p = [
            xx + ca * u - sa * dy,
            yy + sa * u + ca * dy,
            zz - sn * dx + ct * 0.15 * side,
          ],
          n = [ca * sn, sa * sn, ct];
        for (let k = 0; k < 3; k++) {
          const b = v * 3 + k;
          card.pos[b] += (p[k] / 1000 - card.pos[b]) * blend;
          card.nor[b] += (side * n[k] - card.nor[b]) * blend;
        }
      }
      card.cx = xx / 1000;
      card.cy = yy / 1000;
    }
    return st;
  };
}
