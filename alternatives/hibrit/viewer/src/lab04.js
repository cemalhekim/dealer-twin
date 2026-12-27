import * as T from "three";
import { M, box, cyl, std } from "./scene.js";
const pi = Math.PI,
  lerp = (a, b, u) => a + (b - a) * u;
function ramp(t, a, b) {
  const u = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return u * u * (3 - 2 * u);
}
const spin = (a, b, f) =>
  a + 0.5 * Math.atan2(Math.sin(2 * (b - a)), Math.cos(2 * (b - a))) * f;
function group(parent, x = 0, y = 0, z = 0, scale = 1) {
  const g = new T.Group();
  g.position.set(x, y, z);
  g.scale.setScalar(scale);
  parent.add(g);
  return g;
}
// Keep identity, texture and thickness. The post-sweep alignment is illustrative.
function flat(c, x, y, z, a, u = 1) {
  const cs = Math.cos(a),
    sn = Math.sin(a);
  for (let v = 0; v < 32; v++) {
    const w = (Math.floor((v % 16) / 2) - 3.5) * 9,
      h = ((v % 2) - 0.5) * 88,
      k = v * 3;
    const b = [
      x + cs * w - sn * h,
      y + sn * w + cs * h,
      z + (v >= 16 ? -0.15 : 0.15),
    ];
    for (let i = 0; i < 3; i++) {
      c.pos[k + i] = lerp(c.pos[k + i], 0.001 * b[i], u);
      c.nor[k + i] = lerp(c.nor[k + i], i === 2 ? (v >= 16 ? -1 : 1) : 0, u);
    }
  }
}
export function lab(scene, K, D) {
  const base = group(scene, 0, 0, 0, 0.001),
    tray = group(base),
    cam = group(tray, 535, -147, -16),
    belt = group(tray),
    bin = group(base, 530, -125),
    tool = group(K.head, 0, 0, 0, 0.001);
  const amber = std(0xf6a842, 0.36, 0.33),
    blue = std(0x293d49, 0.47, 0.42),
    slate = std(0x405362, 0.52, 0.32);
  const both = [-1, 1];
  tray.add(
    box(729, 475, 14, M.dark, 570, -225, -37),
    box(700, 450, 14, slate, 570, -225, -23),
    box(728, 14, 33, M.alu, 570, -457, -16.5),
  );
  for (const d of both)
    tray.add(
      box(14, 450, 32, M.alu, 570 + 357 * d, -225, -16),
      box(5, 440, 2, M.accent, 570 + 357 * d, -225, 0),
    );
  for (const x of [251, 890])
    for (const y of [-65, -385]) tray.add(cyl(17, 186, blue, x, y, -137));
  const turn = group(cam),
    jaws = [],
    sides = [];
  for (const d of both) {
    const side = group(cam),
      jaw = group(turn);
    side.add(box(7, 267, 13, M.alu), box(2, 266, 10, M.accent, -4 * d, 0, 1));
    jaw.add(box(6, 116, 14, amber), box(3, 108, 11, M.rubber, -d * 4, 0, 0));
    for (const y of [-48, 48]) jaw.add(cyl(2, 3, M.steel, 0, y, 8));
    jaws.push(jaw);
    sides.push(side);
  }
  cam.add(
    cyl(95, 1, blue, 0, 0, -0.55),
    new T.Mesh(new T.TorusGeometry(91, 1, 10, 90), M.accent),
  );
  const bed = group(belt, 535, -173, -16);
  bed.add(box(390, 344, 1, M.rubber, 0, 0, -0.45));
  const ribs = Array.from({ length: 17 }, () => box(388, 1.3, 0.22, slate));
  bed.add(...ribs);
  for (const d of both) {
    const guide = box(6, 170, 11, M.alu, 535 + d * 109, -232, -10);
    guide.rotation.z = -d * 0.84;
    belt.add(guide, box(5, 49, 10, M.accent, 535 + d * 49, -311, -10));
  }
  const roller = group(belt, 535, -317, -4);
  roller.add(cyl(5, 128, M.steel, 0, 0, 0, "x"));
  for (const d of both) {
    roller.add(
      cyl(11.6, 22, M.rubber, d * 26, 0, 0, "x"),
      cyl(11.7, 3, amber, d * 29, 0, 0, "x"),
    );
    belt.add(
      box(9, 24, 25, blue, 535 + d * 60, -317, -4),
      box(3, 72, 17, M.clear, 535 + d * 48, -392, -7.5),
    );
  }
  belt.add(
    box(101, 4, 18, M.accent, 535, -429, -7),
    box(95, 74, 0.5, blue, 535, -390, -16),
  );
  bin.add(
    box(146, 111, 12, blue, 0, 0, -22),
    box(95, 70, 2, M.accent, 0, 0, -17),
  );
  for (const d of both) {
    bin.add(
      box(4, 76, 15, M.clear, d * 48, 0, -8),
      box(96, 4, 15, M.clear, 0, d * 36, -8),
    );
    for (const e of both) bin.add(cyl(8, 202, slate, d * 61, e * 34, -129));
  }
  bin.add(box(368, 56, 22, blue, -170, 0, -224));
  const scoops = [],
    ends = [],
    locks = [];
  const windowMat = std(0xc9ddea, 0.22, 0.15, {
    transparent: true,
    opacity: 0.32,
    depthWrite: false,
    side: T.DoubleSide,
  });

  tool.add(box(65, 90, 3, M.dark, 0, 0, -13.5));
  for (const d of both) {
    const g = group(tool);
    g.add(
      box(2.5, 50, 21, M.clear, 0, 0, -18),
      box(8, 50, 1.2, amber, -d * 3, 0, -28),
    );
    locks.push(g);
  }
  tool.add(box(146, 176, 3, M.clear, 0, 0, -3));
  for (const d of both) {
    const a = group(tool),
      b = group(tool);
    a.add(
      box(3, 166, 35, windowMat),
      box(32, 90, 1, amber, -d * 14, 0, -17),
      box(3, 150, 4, M.accent, 0, 0, 18),
    );
    b.add(box(60, 3, 32, windowMat));
    scoops.push(a);
    ends.push(b);
    for (const e of both)
      tool.add(
        cyl(3, 40, M.steel, d * 55, e * 64, 15),
        box(16, 12, 8, M.alu, d * 55, e * 62, 9),
      );
  }
  const rank = D.poses
    .map((_, i) => i)
    .sort((a, b) => D.poses[a][2] - D.poses[b][2]);
  const arm = D.motion;
  const X = 535,
    Y = -147;
  function packet(S, t) {
    const st =
      arm.steps.find((s) => t <= s.at + (s.key === "B" ? 0.2 : 0.3)) ??
      arm.steps.at(-1);
    const end = arm.steps.at(-1).at;
    const leave = ramp(t, arm.end, arm.end + 0.32);
    const j = arm.arm[Math.round(Math.min(t, arm.end) * 1000 - 388 * leave)];
    const [a, b, yaw] = j;
    K.l1.rotation.z = a;
    K.l2.rotation.z = b;
    K.quill.rotation.z = -yaw - a - b;
    const x = 380 * Math.cos(a) + 420 * Math.cos(a + b),
      y = -130 + 380 * Math.sin(a) + 420 * Math.sin(a + b);
    const dt = t - st.at,
      unload = st.key === "B",
      landing = ramp(dt, -0.06, 0.04) * (1 - ramp(dt, 0.225, 0.3));
    const lift = unload
      ? 1 - ramp(dt, -0.05, 0.05) + ramp(dt, 0.14, 0.2)
      : 1 - landing;
    const z = 40 + lift * 24;
    K.quill.position.z = z / 1000;
    const close = unload
      ? 1 - ramp(dt, 0, 0.11)
      : ramp(dt, 0.04, 0.16) * (1 - ramp(dt, 0.23, 0.3));
    for (let k = 0; k < 2; k++) {
      locks[k].position.x =
        both[k] *
        (34 +
          7 *
            (unload
              ? ramp(dt, 0.02, 0.08)
              : ramp(dt, 0.135, 0.17) - ramp(dt, 0.215, 0.23)));
      scoops[k].position.set(both[k] * lerp(71.5, 33.5, close), 0, -22);
      ends[k].position.set(0, both[k] * lerp(86.5, 46, close), -22);
    }
    let n = 0,
      held = 0;
    for (const p of arm.steps) {
      for (const i of p.ids) {
        const f = ramp(t, p.at + 0.04, p.at + 0.17);
        if (f > 0) {
          const h = ramp(t, p.at + 0.16, p.at + 0.225);
          const dest = lerp(
            z - 17 - n * 0.3,
            -15.85 + (32 - n) * 0.3,
            ramp(t, end + 0.07, end + 0.15),
          );
          const placed = t >= end + 0.15;
          flat(
            S.cards[i],
            placed ? 530 : x,
            placed ? -125 : y,
            lerp(0.15 + (n % 4) * 0.3, dest, h),
            placed ? -pi / 2 : -yaw,
            f,
          );
          if (h === 1) held++;
        }
        n++;
      }
    }
    return [
      unload
        ? t >= end + 0.15
          ? "Tek pakette bırakıldı"
          : "Kasete taşı"
        : (dt < 0 ? "Konuma git" : "Paketi al") + " · " + st.key,
      held + " / 33 kart · 300 ms/durak varsayımı",
    ];
  }
  function align(S, u) {
    const jam = S.k === "jam",
      stages = jam ? D.friction : D.free;
    const center = ramp(u, 0, 0.55);
    const k = Math.max(0, Math.min(2, Math.floor((u - 0.55) / 0.54))),
      t = u - 0.55 - 0.54 * k;
    const step = stages[k],
      close = ramp(t, 0.12, 0.34),
      open = k < 2 ? ramp(t, 0.36, 0.53) : 0;
    turn.rotation.z =
      (lerp(k ? stages[k - 1].axis : 45, step.axis, ramp(t, 0, 0.12)) * pi) /
      180;
    const gap = lerp(123, step.gap, close * (1 - open));
    for (let i = 0; i < 2; i++) {
      sides[i].position.set(
        both[i] * lerp(209, 62, center * (1 - ramp(u, 0.55, 0.72))),
        0,
        6.6,
      );
      jaws[i].position.set(
        both[i] * (gap / 2 + 5.5),
        0,
        lerp(-9, 7, ramp(u, 0.53, 0.66)),
      );
    }
    for (const [j, i] of rank.entries()) {
      const [x, y, z, a] = D.poses[i];
      const th = spin(k ? stages[k - 1].theta[i] : a, step.theta[i], close);
      flat(
        S.cards[i],
        lerp(x, X, center),
        lerp(y, Y, center),
        lerp(z, -15.85 + 0.3 * j, center),
        th,
        ramp(u, 0, 0.08),
      );
    }
    return [
      u < 0.55
        ? "Ön merkezleme"
        : u < 2.1
          ? step.axis + "° · " + gap.toFixed(1) + " mm"
          : jam
            ? "Sıkışma · 1/33 sığıyor"
            : "İdeal model · 33/33 sığıyor",
      jam ? "μ = 0,05 · Açısal hesap" : "μ = 0 · Katmanlar ideal kabul edildi",
    ];
  }
  function feed(S, u) {
    belt.position.z = -22 * (1 - ramp(u, 0, 0.14));
    const pitch = 0.083 / 1.4 + 0.02;
    roller.rotation.x = -Math.max(0, u) * 120;
    ribs.forEach(
      (g, i) => (g.position.y = 161 - ((i * 20 + Math.max(0, u) * 1400) % 340)),
    );
    let count = 0;
    for (const [j, i] of rank.entries()) {
      const [x, y, z, a] = D.poses[i],
        d = u - j * pitch;
      const f = ramp(d, -0.28, 0.09),
        drive = ramp(d, 0.09, 0.19),
        drop = ramp(d, 0.17, 0.22);
      if (d >= 0.22) count++;
      flat(
        S.cards[i],
        lerp(x, X, f),
        lerp(y, -276, f) - 114 * drive,
        lerp(lerp(z, -15.85, f), -15.85 + 0.3 * j, drop),
        spin(a, pi / 2, f),
        ramp(u, 0, 0.08),
      );
    }
    return [
      count === 33 ? "Kaset doldu" : "Tekilleştirme · " + count + " / 33",
      "Şematik besleme · 1,4 m/s hedef bant hızı",
    ];
  }
  return {
    setup(S) {
      S.stop = S.T;
      const p = S.k === "packet";
      S.T = p ? arm.end + 0.98 : S.stop + (S.k === "belt" ? 3.45 : 2.7);
      S.phases = p
        ? arm.steps.map((q) => [q.start, "", q.key])
        : [
            [0.15, "", "Süpür"],
            [2.12, "", "Yakala"],
            [S.stop, "", S.k === "belt" ? "Bant" : "Hizala"],
          ];
    },
    draw(S, t) {
      const p = S.k === "packet",
        b = S.k === "belt";
      scene.userData.rear.visible = tray.visible = K.blade.visible = !p;
      bin.visible = tool.visible = p;
      belt.visible = b;
      cam.visible = !b;
      if (p) return packet(S, t);
      const u = t - S.stop;
      const state = b ? feed(S, u) : align(S, u);
      return u < 0
        ? [
            t < 2.1 ? "33 kart · Süpürme" : "16 mm · Sığ tepsi",
            "MuJoCo kaydı · 2,385 s temizlik",
          ]
        : state;
    },
  };
}
