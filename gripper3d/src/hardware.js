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
const brass = finish(0xd7ac69, 0.78, 0.26);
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
export function assembly(b, section, lean=false) {
  const tool = group(b.tool),
    pad = group(b.pad),
    slide = lean ? null : group(b.feed),
    jaw = lean ? null : group(b.rotor);
  const sc = group(b.scoop),
    magazine = lean ? null : group(b.magazine),
    deck = group(b.world);
  if(lean){
    box(tool,graphite,-32,0,0,140,80,5,3);
    shaft(tool,alloy,0,0,12,29,17);
    shaft(tool,chrome,0,0,-24,14,15);
    shaft(tool,orange,0,0,-32,14,2);
    shaft(pad,brass,0,0,9,7,5);
  }
  // Load paths from the wrist to both drop brackets and the transverse slide.
  box(tool, graphite, -92, 0, 2, 24, 205, 10, 3);
  box(tool, alloy, -92, 0, 7, 18, 202, 2);
  if (!lean) {
  box(tool, graphite, 0, 71, 2, 32, 71, 9, 3);
  box(tool, alloy, 0, 72, 7, 25, 64, 2);
  box(tool, graphite, 0, 100, -13, 23, 11, 30, 2);
  box(tool, alloy, 0, 99, -25, 26, 17, 5);
  }
  for (const s of [-1, 1]) {
    box(tool, alloy, -99, 99 * s, -23, 18, 8, 46, 3);
    shaft(tool, graphite, -100, 99 * s, -45, 10, 10, "y");
    shaft(tool, chrome, -100, 104 * s, -45, 6, 2, "y");
    shaft(tool, rubber, -100, 105.2 * s, -45, 3, 0.6, "y", 6);
    for (const y of [44, 68, 95]) screw(tool, -92, y * s, 8, 2.6);
    if(!lean) for (const y of [62, 97]) screw(tool, s * 8, y, 8);
    for (const x of [-70, 33]) screw(tool, x, s * 29, 2.45, 3);
    box(tool, graphite, -29.5, 37 * s, 3, 132, 5, 4);
  }
  shaft(tool, graphite, 0, 0, 3.2, 32, 3.6);
  shaft(tool, graphite, 0, 0, 21, 24, 3);
  shaft(tool, orange, 0, 0, 24, 18, 3);
  shaft(tool, alloy, 0, 0, 29, 16, 8);
  for (let i = 0; i < 8; i++)
    screw(tool, 26 * Math.cos((i * Math.PI) / 4), 26 * Math.sin((i * Math.PI) / 4), 20, 1.55);
  badge(tool, lean?"ASTRA   /   04":"ASTRA   /   01", -56, 0, lean?2.65:2.1, 44, 10);
  // The rod extends with the measured pad stroke. Its sleeve stays on the tool.
  shaft(tool, graphite, 0, 0, -10, 14, 18);
  shaft(tool, alloy, 0, 0, -19, 11, 3);
  shaft(pad, graphite, 0, 0, 2, 11, 4);
  shaft(pad, alloy, 0, 0, 5, 10, 4);

  const ram = shaft(b.tool, chrome, 0, 0, 0, 6, 1);
  ram.name = "padRam";
  const tubes=lean?[10,8].map(r=>shaft(b.tool,alloy,0,0,0,r,1)):[];

  if (!lean) {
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
  }
  // Split trunnions leave the card path unobstructed.
  for (const s of [-1, 1]) {
    shaft(sc, chrome, 0, s * 71, 0, 4.5, 53, "y");
    shaft(sc, graphite, 0, s * 51, 0, 8, 9, "y");
    shaft(sc, orange, 0, s * 56, 0, 7, 2, "y");
    box(sc, alloy, -5, 48 * s, 0, 14, 5, 20, 2);
    for (const [x, y] of [
      [-117, 76],
      [-99, 76],
      [-50, 48],
      [-10, 48],
    ])
      screw(sc, x, s * y, 22, 1.55);
  }
  // One fixed servo and two trunnions drive the lower door. The feed
  // roller travels with the door, including its non-spinning bearing blocks.
  const gate = group(b.trapdoor);
  for (const s of [-1, 1]) {
    // Recess the trunnion in the same radiused cheek that supports the guide.
    shaft(gate, chrome, -82, 67.5 * s, -19, 2.8, 10.5, "y");
    box(sc, alloy, -82, 69 * s, -13.6, 10, 8, 20.8, 4);
    shaft(sc, graphite, -82, 72.85 * s, -19, 3.25, 0.5, "y");
    shaft(sc, chrome, -82, 73.1 * s, -19, 2.25, 0.25, "y", 6);
    box(gate, graphite, -56, 49 * s, -15, 14, 4, 8, 1.8);
  }
  box(sc, graphite, -82, 84, -19, 21, 21, 15, 3);
  shaft(sc, orange, -82, 74, -19, 6, 2, "y");
  shaft(gate, chrome, -82, 95, -19, 4, 2, "y");
  box(gate, graphite, -82, 96, -19, 6, 1, 1);
  batch(gate);
  // Bearing carriers follow the slide displacement but do not spin with the tyres.
  const carriers = [];
  for (const [name, width, r, drive] of [
    ["roller", 80, 7, 1],
    ["guide", 69, 5, 1],
    ["feeder", 54, 5, -1],
  ]) {
    const mount = group(name === "feeder" ? b.trapdoor : b.scoop),
      spin = group(b[name]);
    const [x, z] = section[name];
    mount.name = name + "Bearing";
    carriers.push({ mount, body: b[name] });
    shaft(spin, chrome, 0, 0, 0, 2.8, width * 2 + 7, "y");
    for (const s of [-1, 1]) {
      const y = s * width;
      shaft(mount, alloy, 0, y, 0, r, 8, "y");
      shaft(mount, graphite, 0, y + 3.65 * s, 0, r * 0.78, 0.9, "y");
      shaft(spin, brass, 0, y + 4 * s, 0, 2.25, 0.42, "y", 6);
      if (name !== "feeder") {
        box(sc, graphite, x - 1, y, z + 5, 2 * r + 3, 4, 2 * r + 12, 2);
        box(sc, alloy, x - 1, y, z + 13, 2 * r + 4, 7, 4);
        shaft(sc, chrome, x - 2, y, z + 10, 1.7, 10);
      }
    }
    const length = { roller: 22, guide: 15, feeder: 10 }[name];
    const end = width + 4 + length;
    shaft(mount, graphite, 0, drive * (end - length / 2), 0, r + 2, length, "y");
    shaft(mount, orange, 0, drive * (end - 0.6), 0, r + 2.03, 1.2, "y");
    const cap = part(mount, new T.SphereGeometry((r + 2) * 0.001, 32, 16), graphite, 0, drive * end, 0);
    cap.scale.y = 0.32;
    shaft(mount, alloy, 0, drive * (end + (r + 2) * 0.31), 0, r * 0.52, 0.35, "y");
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
  // A single, bolted-down clear magazine. Only the spring plate moves.
  if (!lean) {
  box(magazine, graphite, 0, 0, 3, 83, 108, 6, 3);
  box(magazine, alloy, 0, 0, 6, 74, 99, 2, 1);
  }
  for (const s of [-1, 1]) {
    if(!lean) for (const sign of [-1, 1]) screw(magazine, sign * 38, s * 49, 6, 2);
    box(deck, alloy, 450 + s * 62.5, 35, 80, 6, 161, 3);
    box(deck, alloy, 450, 35 + s * 77.5, 80, 122, 6, 3);
    for (const t of [-1, 1]) screw(deck, 450 + s * 62.5, 35 + t * 76, 81.7, 2);
  }
  for (const g of [tool, pad, slide, jaw, sc, deck, magazine]) if(g) batch(g);
  const magazineSpring = !lean && pipe(
    magazine,
    chrome,
    1.65,
    Array.from({ length: 145 }, (_, i) => {
      const a = (i * Math.PI) / 12;
      return [21 * Math.cos(a), 21 * Math.sin(a), (i / 144) * 38];
    }),
  );
  if(!lean) magazineSpring.position.z = 0.007;
  const inv = new T.Quaternion(),
    invPosition = new T.Vector3();
  return () => {
    if(!lean) magazineSpring.scale.z = (b.follower.position.z - 0.009) / 0.038;
    const depth = b.tool.position.distanceTo(b.pad.position);
    ram.position.z = -depth / 2;
    ram.scale.z = depth * 1000;
    tubes.forEach((g,i)=>{
      const h= (depth-.033)*(.34+.31*i);
      g.position.z=-.032-h/2;g.scale.z=1000*h;
    });
    for (const { mount, body } of carriers) {
      inv.copy(mount.parent.quaternion).invert();
      mount.position.copy(body.position).sub(mount.parent.position).applyQuaternion(inv);
    }
    inv.copy(b.scoop.quaternion).invert();
    const z = invPosition.copy(b.presser.position).sub(b.scoop.position).applyQuaternion(inv).z + 0.001;
    for (const spring of springs) {
      spring.position.z = z;
      spring.scale.z = (0.02 - z) / 0.02;
    }
  };
}

// Stäubli TS2-80, 380 + 420 mm links, optional 400 mm Z stroke.
// The shell is illustrative, not the manufacturer CAD. Origin of joint 1 faces the players (+Y).
export const ARM = { first: 0.38, second: 0.42, baseY: -0.1, zHome: 0.3935, stroke: 0.4 };
export function scara(world) {
  const root = group(world),
    base = group(root, 0, ARM.baseY * 1000),
    first = group(root, 0, ARM.baseY * 1000, 411.5),
    second = group(root),
    wrist = group(root);
  first.name = "upperArm";
  second.name = "forearm";
  wrist.name = "quill";
  box(base, graphite, 0, 0, -16, 200, 200, 32, 9);
  box(base, graphite, 0, 0, 10, 190, 190, 20, 11);
  for (const x of [-80, 80]) for (const y of [-80, 80]) screw(base, x, y, 20, 8);
  shaft(base, alloy, 0, 0, 30, 88, 20);
  shaft(base, ceramic, 0, 0, 178, 82, 280);
  shaft(base, graphite, 0, 0, 322, 83, 14);
  shaft(base, ceramic, 0, 0, 345, 82, 36);
  shaft(base, chrome, 0, 0, 367, 76, 11);
  const length = ARM.first * 1000;
  box(first, ceramic, length / 2, 0, 0, length, 153, 80, 14);
  for (const x of [0, length]) {
    shaft(first, ceramic, x, 0, 0, 78, 80);
    shaft(first, alloy, x, 0, 40, 65, 6);
    for (let i = 0; i < 8; i++)
      screw(first, x + 59 * Math.cos((i * Math.PI) / 4), 59 * Math.sin((i * Math.PI) / 4), 43, 3);
  }
  shaft(first, graphite, length, 0, 53, 64, 26);
  shaft(first, chrome, length, 0, 57, 65, 6);
  const end = ARM.second * 1000;
  box(second, graphite, 197, 0, -29, 500, 151, 21, 10);
  box(second, ceramic, 122, 0, 80, 384, 158, 198, 33);
  box(second, ceramic, 335, 0, 29, 216, 139, 96, 23);
  shaft(second, ceramic, end, 0, 20, 56, 110);
  shaft(second, graphite, end, 0, -43, 32, 14);
  shaft(second, chrome, end, 0, -58, 22, 18);
  shaft(second, alloy, end, 0, 76, 28, 8);
  shaft(second, led, 14, 0, 183, 12, 10);
  for (let i = 0; i < 9; i++) box(second, graphite, 30 + i * 10, 0, 179, 4, 69, 2);
  badge(second, "TS2-80", 151, -79.2, 69, 159, 33, rad);
  badge(second, "TS2-80", 151, 79.2, 69, 159, 33, -rad);
  pipe(second, rubber, 7, [
    [263, 0, 170],
    [279, 0, 193],
    [304, 0, 192],
    [328, 0, 145],
    [355, 0, 79],
  ]);
  shaft(wrist, chrome, 0, 0, 361, 12.5, 660);
  shaft(wrist, graphite, 0, 0, 691, 19.75, 10);
  for (const g of [base, first, second, wrist]) batch(g);
  function update(tool) {
    const dx = tool.x,
      dy = tool.y - ARM.baseY,
      r = Math.hypot(dx, dy);
    const { first: a, second: b } = ARM;
    const theta =
      Math.atan2(dy, dx) - Math.acos(T.MathUtils.clamp((r * r + a * a - b * b) / (2 * a * r), -1, 1));
    first.rotation.z = theta;
    second.position.set(a * Math.cos(theta), ARM.baseY + a * Math.sin(theta), 0.516);
    second.rotation.z = Math.atan2(tool.y - second.position.y, tool.x - second.position.x);
    wrist.position.copy(tool);
  }
  return { root, update };
}
