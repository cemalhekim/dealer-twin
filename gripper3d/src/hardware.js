// Render-only engineering detail. Coordinates below are millimetres in the
// local frame of the corresponding MuJoCo body. Keep moving interfaces separate.
import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const finish = (color, metalness, roughness) => new T.MeshStandardMaterial({ color, metalness, roughness });
const ceramic = finish(0xe6e9e9, 0.23, 0.27),
  alloy = finish(0xb6c1ca, 0.8, 0.29);
const chrome = finish(0xe4eef5, 0.94, 0.17),
  graphite = finish(0x26303c, 0.65, 0.34);
const rubber = finish(0x10161c, 0.07, 0.65),
  orange = finish(0xf47723, 0.43, 0.29);
const brass = finish(0xd7ac69, 0.78, 0.26),
  blue = finish(0x1471af, 0.19, 0.29);
const led = new T.MeshStandardMaterial({ color: 0x9ffff6, emissive: 0x00bdae, emissiveIntensity: 1.5 });
const rad = Math.PI / 2;
function group(parent, x = 0, y = 0, z = 0) {
  const g = new T.Group();
  parent.add(g);
  g.position.set(x, y, z).multiplyScalar(0.001);
  return g;
}
function part(parent, geo, mat, x, y, z) {
  const m = new T.Mesh(geo, mat);
  m.position.set(x, y, z).multiplyScalar(0.001);
  m.castShadow = m.receiveShadow = true;
  parent.add(m);
  return m;
}
function box(p, m, x, y, z, w, d, h, r = 1) {
  return part(p, new RoundedBoxGeometry(w * 0.001, d * 0.001, h * 0.001, 2, r * 0.001), m, x, y, z);
}
function shaft(p, m, x, y, z, r, h, axis = "z", sides = 32) {
  const g = new T.CylinderGeometry(r * 0.001, r * 0.001, h * 0.001, sides);
  if (axis === "z") g.rotateX(rad);
  if (axis === "x") g.rotateZ(rad);
  return part(p, g, m, x, y, z);
}
function screw(p, x, y, z, r = 2) {
  shaft(p, chrome, x, y, z, r, 1.2);
  shaft(p, rubber, x, y, z + 0.61, r * 0.51, 0.05, "z", 6);
}
function pipe(p, m, r, points) {
  const curve = new T.CatmullRomCurve3(points.map((a) => new T.Vector3(...a).multiplyScalar(0.001)));
  return part(p, new T.TubeGeometry(curve, Math.max(28, points.length), r * 0.001, 8, false), m, 0, 0, 0);
}
// Batch fixed parts per local frame so each finish costs one draw call.
function batch(p) {
  const sets = new Map();
  for (const mesh of [...p.children]) {
    if (!mesh.isMesh) continue;
    mesh.updateMatrix();
    const g = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry;
    g.applyMatrix4(mesh.matrix);
    if (!sets.has(mesh.material)) sets.set(mesh.material, []);
    sets.get(mesh.material).push(g);
    p.remove(mesh);
  }
  for (const [m, gs] of sets) part(p, mergeGeometries(gs), m, 0, 0, 0);
}
function badge(p, text, x, y, z, w, h, angle = 0) {
  if (typeof document === "undefined") return; // geometry-only test runner
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = Math.round((512 * h) / w);
  const g = c.getContext("2d");
  g.fillStyle = "#18222c";
  g.fillRect(0, 0, 512, c.height);
  g.fillStyle = "#ff8031";
  g.fillRect(0, 0, 18, c.height);
  g.fillStyle = "#f1f5f7";
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.font = "bold " + Math.floor(c.height * 0.57) + "px Helvetica, sans-serif";
  g.fillText(text, 265, c.height * 0.54, 440);
  const map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  const panel = part(
    p,
    new T.PlaneGeometry(w * 0.001, h * 0.001),
    new T.MeshStandardMaterial({ map }),
    x,
    y,
    z,
  );
  panel.rotation.x = angle;
}
export function assembly(b, section) {
  const tool = group(b.tool),
    pad = group(b.pad),
    slide = group(b.feed),
    jaw = group(b.rotor);
  const sc = group(b.scoop),
    carriage = group(b.carriage),
    deck = group(b.world);
  // Load paths from the wrist to both drop brackets and the transverse slide.
  box(tool, graphite, -137, 0, 2, 24, 205, 10, 3);
  box(tool, alloy, -137, 0, 7, 18, 202, 2);
  box(tool, graphite, 0, 79, 2, 32, 55, 9, 3);
  box(tool, alloy, 0, 80, 7, 25, 48, 2);
  box(tool, graphite, 0, 100, -13, 23, 11, 30, 2);
  box(tool, alloy, 0, 99, -25, 26, 17, 5);
  for (const s of [-1, 1]) {
    box(tool, alloy, -144, 99 * s, -23, 18, 8, 46, 3);
    shaft(tool, graphite, -145, 99 * s, -45, 10, 10, "y");
    shaft(tool, chrome, -145, 104 * s, -45, 6, 2, "y");
    shaft(tool, rubber, -145, 105.2 * s, -45, 3, 0.6, "y", 6);
    for (const y of [44, 68, 95]) screw(tool, -137, y * s, 8, 2.6);
    for (const y of [62, 97]) screw(tool, s * 8, y, 8);
    for (const x of [-109, 127]) screw(tool, x, s * 48, 2.45, 3);
    box(tool, graphite, 0, 54 * s, 3, 242, 5, 4);
  }
  shaft(tool, graphite, 0, 0, 3.2, 32, 3.6);
  shaft(tool, graphite, 0, 0, 21, 24, 3);
  shaft(tool, orange, 0, 0, 24, 18, 3);
  shaft(tool, alloy, 0, 0, 29, 16, 8);
  for (let i = 0; i < 8; i++)
    screw(tool, 26 * Math.cos((i * Math.PI) / 4), 26 * Math.sin((i * Math.PI) / 4), 20, 1.55);
  badge(tool, "ASTRA   /   01", 81, 12, 2.12, 78, 15);
  for (let i = 0; i < 6; i++) box(tool, alloy, -100 + i * 8, 0, 2.5, 3, 68, 1);
  box(tool, graphite, 50, -40, 3, 43, 23, 3);
  for (const x of [37, 63]) screw(tool, x, -45, 16);
  for (const [x, y, z] of [
    [48, -37, 16],
    [0, -19, 21],
  ]) {
    shaft(tool, brass, x, y, z + 2, 4.2, 5, "z", 6);
    shaft(tool, blue, x, y, z + 5, 4, 2);
  }
  pipe(tool, blue, 2.6, [
    [48, -37, 21],
    [48, -37, 32],
    [32, -36, 45],
    [8, -27, 43],
    [0, -19, 34],
    [0, -19, 26],
  ]);
  // The rod extends with the measured pad stroke. Its sleeve stays on the tool.
  shaft(tool, graphite, 0, 0, -10, 14, 18);
  shaft(tool, alloy, 0, 0, -19, 11, 3);
  shaft(pad, graphite, 0, 0, 2, 15, 4);
  shaft(pad, alloy, 0, 0, 5, 10, 4);
  for (const s of [-1, 1]) for (const y of [-24, 24]) screw(pad, 20 * s, y, 0);
  const ram = shaft(b.tool, chrome, 0, 0, 0, 6, 1);
  ram.name = "padRam";
  box(slide, alloy, 0, 16, 18, 19, 21, 18, 2);
  box(slide, graphite, 0, 16, 23, 24, 26, 7, 2);
  for (const side of [-1, 1]) {
    shaft(slide, chrome, side * 8, 22, 30, 2, 59, "y");
    box(slide, alloy, side * 12, 15, 0, 2, 21, 17);
    for (const z of [-5, 5]) shaft(slide, graphite, side * 13, 18, z, 1.6, 1, "x", 6);
    shaft(jaw, chrome, side * 8, -3, 2, 1.2, 9);
    shaft(jaw, graphite, side * 8, -3, 6, 2, 2);
    pipe(
      jaw,
      chrome,
      0.24,
      Array.from({ length: 49 }, (_, i) => [
        side * 8 + 1.65 * Math.cos((i * Math.PI) / 6),
        -3 + 1.65 * Math.sin((i * Math.PI) / 6),
        0.9 + i * 0.09,
      ]),
    );
  }
  shaft(slide, alloy, 0, 5, 0, 10, 3, "y");
  box(slide, orange, 0, 27, 0, 22, 3, 17);
  box(slide, led, 0, 29, 0, 9, 1, 2);
  // Split trunnions leave the card path unobstructed.
  for (const s of [-1, 1]) {
    shaft(sc, chrome, 0, s * 71, 0, 4.5, 53, "y");
    shaft(sc, graphite, 0, s * 51, 0, 8, 9, "y");
    shaft(sc, orange, 0, s * 56, 0, 7, 2, "y");
    box(sc, alloy, -5, 48 * s, 0, 14, 5, 20, 2);
    box(sc, graphite, -28, 48 * s, 20, 55, 4, 4);
    box(sc, graphite, -108, 76 * s, 20, 29, 4, 4);
    box(sc, graphite, -75, 62 * s, 20, 51, 4, 4).rotation.z = -s * 0.61;
    for (const [x, y] of [
      [-117, 76],
      [-99, 76],
      [-50, 48],
      [-10, 48],
    ])
      screw(sc, x, s * y, 22, 1.55);
  }
  // Bearing carriers follow the slide displacement but do not spin with the tyres.
  const carriers = [];
  for (const [name, width, r, drive] of [
    ["roller", 80, 7, 1],
    ["guide", 69, 5, 1],
    ["feeder", 54, 5, -1],
  ]) {
    const mount = group(b.scoop),
      spin = group(b[name]);
    const [x, z] = section[name];
    mount.name = name + "Bearing";
    carriers.push({ mount, body: b[name] });
    shaft(spin, chrome, 0, 0, 0, 2.8, width * 2 + 8, "y");
    for (const s of [-1, 1]) {
      const y = s * width;
      shaft(mount, alloy, 0, y, 0, r, 8, "y");
      shaft(mount, graphite, 0, y + 4 * s, 0, r * 0.78, 2, "y");
      shaft(spin, brass, 0, y + 5 * s, 0, 2.5, 1.5, "y", 6);
      if (name !== "feeder") {
        box(sc, graphite, x - 1, y, z + 5, 2 * r + 3, 4, 2 * r + 12, 2);
        box(sc, alloy, x - 1, y, z + 13, 2 * r + 4, 7, 4);
        shaft(sc, chrome, x - 2, y, z + 10, 1.7, 10);
      }
    }
    const length = name === "roller" ? 26 : 17;
    shaft(mount, graphite, 0, drive * (width + 5 + length / 2), 0, r + 2, length, "y");
    shaft(mount, orange, 0, drive * (width + length + 2), 0, r + 2.1, 2, "y");
    shaft(mount, alloy, 0, drive * (width + length + 5), 0, r, 1, "y");
    batch(mount);
    batch(spin);
  }
  box(sc, graphite, -32, 0, 22, 17, 101, 6, 2);
  for (const s of [-1, 1]) {
    screw(sc, -32, s * 46, 25);
    shaft(sc, alloy, -32, s * 28, 22, 6, 9);
    shaft(sc, orange, -32, s * 28, 27, 5, 1.5);
  }
  box(sc, alloy, -32, 0, 27, 16, 25, 6);
  const springs = [];
  for (const y of [-28, 28]) {
    const spring = pipe(
      b.scoop,
      chrome,
      0.65,
      Array.from({ length: 97 }, (_, i) => [
        -32 + 4 * Math.cos((i * Math.PI) / 8),
        y + 4 * Math.sin((i * Math.PI) / 8),
        (i / 96) * 20,
      ]),
    );
    shaft(b.presser, alloy, 0.49, y, 19, 2, 36);
    springs.push(spring);
  }
  // Fixed rails under the translating cassette block and steel lips on the bin.
  box(deck, graphite, 0, 250, -2, 333, 119, 6, 3);
  for (const s of [-1, 1]) {
    box(carriage, graphite, 52.5, s * 42, 7, 37, 11, 8);
    for (const x of [44, 61]) screw(carriage, x, s * 42, 11);
    box(deck, alloy, 0, 250 + s * 45, 2, 322, 8, 4);
    box(deck, alloy, 450 + s * 62.5, -50, 80, 7, 161, 3);
    box(deck, alloy, 450, -50 + s * 77.5, 80, 122, 7, 3);
    box(deck, graphite, 450 + s * 63, -50, 8, 8, 164, 16);
    for (const t of [-1, 1]) screw(deck, 450 + s * 62.5, -50 + t * 76, 81.7, 2);
  }
  badge(deck, "RETURN", 450, -130.2, 45, 75, 15, rad);
  for (const x of [0, 105]) {
    badge(carriage, x ? "B   /   02" : "A   /   01", x, -52.2, 26, 48, 14, rad);
    for (const s of [-1, 1]) {
      box(carriage, alloy, x + s * 36, 0, 48, 6.3, 103, 4);
      box(carriage, graphite, x, -52, 8, 79, 4, 11);
      box(carriage, orange, x + s * 31, -52, 26, 3, 1, 27);
    }
  }
  for (const g of [tool, pad, slide, jaw, sc, deck, carriage]) batch(g);
  const inv = new T.Quaternion(),
    invPosition = new T.Vector3();
  return () => {
    const depth = b.tool.position.distanceTo(b.pad.position);
    ram.position.z = -depth / 2;
    ram.scale.z = depth * 1000;
    inv.copy(b.scoop.quaternion).invert();
    for (const { mount, body } of carriers)
      mount.position.copy(body.position).sub(b.scoop.position).applyQuaternion(inv);
    const z = invPosition.copy(b.presser.position).sub(b.scoop.position).applyQuaternion(inv).z + 0.001;
    for (const spring of springs) {
      spring.position.z = z;
      spring.scale.z = (0.02 - z) / 0.02;
    }
  };
}

export function scara(world) {
  const root = group(world),
    base = group(root, 0, -60),
    first = group(root, 0, -60, 365),
    second = group(root),
    wrist = group(root);
  first.name = "upperArm";
  second.name = "forearm";
  wrist.name = "quill";
  for (const [z, r, h, m] of [
    [7, 84, 14, graphite],
    [19, 73, 11, alloy],
    [32, 65, 16, graphite],
    [162, 58, 250, ceramic],
    [289, 59, 9, orange],
    [307, 61, 28, graphite],
    [324, 55, 9, chrome],
  ])
    shaft(base, m, 0, 0, z, r, h);
  for (let i = 0; i < 10; i++) screw(base, 76 * Math.cos(i * 0.628), 76 * Math.sin(i * 0.628), 14, 4);
  for (const [g, r] of [
    [first, 56],
    [second, 48],
  ]) {
    box(g, ceramic, 212.5, 0, 0, 425, r * 1.86, 76, 15);
    box(g, graphite, 212.5, 0, -28, 410, r * 1.9, 14, 5);
    for (const x of [0, 425]) {
      shaft(g, ceramic, x, 0, 0, r, 76);
      shaft(g, graphite, x, 0, 38, r * 0.91, 5);
      shaft(g, alloy, x, 0, 42, r * 0.7, 5);
      for (let i = 0; i < 6; i++)
        screw(g, x + r * 0.8 * Math.cos((i * Math.PI) / 3), r * 0.8 * Math.sin((i * Math.PI) / 3), 41, 3);
    }
    for (let i = 0; i < 7; i++) box(g, graphite, 93 + i * 9, 0, 38, 4, 51, 1.2);
    badge(g, "ASTRA", 278, -r * 0.93 - 0.1, 4, 111, 26, rad);
    box(g, orange, 344, 0, 2, 12, r * 1.87, 73, 5);
  }
  // Paired pneumatic lines and clamps routed along the upper link.
  for (const y of [-12, 12]) {
    shaft(second, brass, 31, y, 44, 6, 10, "z", 6);
    shaft(second, brass, 387, y, 44, 6, 12, "z", 6);
    pipe(second, y < 0 ? rubber : blue, 4, [
      [31, y, 48],
      [37, y, 66],
      [74, y, 71],
      [156, y, 55],
      [278, y, 55],
      [355, y, 69],
      [381, y, 65],
      [387, y, 49],
    ]);
  }
  for (const x of [180, 265]) {
    box(second, graphite, x, 0, 46, 15, 51, 16, 3);
    box(second, alloy, x, 0, 60, 12, 48, 4);
    for (const y of [-20, 20]) screw(second, x, y, 62);
  }
  shaft(first, graphite, 425, 0, 49, 41, 20);
  shaft(first, orange, 425, 0, 50, 42, 6);
  shaft(second, graphite, 425, 0, -44, 34, 20);
  shaft(second, chrome, 425, 0, -56, 27, 6);
  shaft(second, graphite, 425, 0, 78, 30, 74);
  shaft(second, led, 425, 0, 110, 30.5, 4);
  shaft(wrist, chrome, 0, 0, 279.5, 12, 497);
  shaft(wrist, graphite, 0, 0, 528, 15, 10);
  for (const g of [base, first, second, wrist]) batch(g);
  function update(tool) {
    const dx = tool.x,
      dy = tool.y + 0.06;
    const theta = Math.atan2(dy, dx) - Math.acos(Math.min(1, Math.hypot(dx, dy) / 0.85));
    first.rotation.z = theta;
    second.position.set(0.425 * Math.cos(theta), -0.06 + 0.425 * Math.sin(theta), 0.46);
    second.rotation.z = Math.atan2(tool.y - second.position.y, tool.x - second.position.x);
    wrist.position.copy(tool);
  }
  return { root, update };
}
