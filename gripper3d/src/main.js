// 3D viewer for the dealer EOAT: plays back a MuJoCo recording (physics/run_scenario.py).
// Physics frame: x right, y towards the players, z up (metres). three.js is y-up, so every
// physics object lives in `world`, rotated -90 deg about x.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const DATA = window.SCENARIO;
const META = DATA.meta;
const FRAMES = DATA.frames;
const CAPS = DATA.captions;
const DURATION = META.duration;
const params = new URLSearchParams(location.search);

// ------------------------------------------------------------------ renderer, scene, camera
const host = document.getElementById("view");
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
host.appendChild(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.domElement.className = "labels";
host.appendChild(labelRenderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14171c);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;

const camera = new THREE.PerspectiveCamera(38, 1, 0.005, 20);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;

const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(0.6, 2.2, 0.9);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -1.1, right: 1.1, top: 1.1, bottom: -1.1, near: 0.5, far: 4 });
sun.shadow.bias = -0.0004;
scene.add(sun, new THREE.HemisphereLight(0xdfe8ff, 0x20301f, 0.5));

const world = new THREE.Group();
world.rotation.x = -Math.PI / 2;
scene.add(world);

// physics (x, y, z) -> three
const P = (x, y, z) => new THREE.Vector3(x, z, -y);

// ------------------------------------------------------------------ textures
function canvasTex(w, h, draw) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

const RED = new Set(["♥", "♦"]);
function cardFace(label) {
  const rank = label.slice(0, -1);
  const suit = label.slice(-1);
  return canvasTex(256, 358, (g, w, h) => {
    g.fillStyle = "#fbfaf6";
    g.fillRect(0, 0, w, h);
    g.strokeStyle = "#c9c4b8";
    g.lineWidth = 4;
    g.strokeRect(6, 6, w - 12, h - 12);
    g.fillStyle = RED.has(suit) ? "#c8102e" : "#111";
    g.textAlign = "center";
    g.font = "bold 58px Georgia, serif";
    g.fillText(rank, 40, 70);
    g.font = "48px Georgia, serif";
    g.fillText(suit, 40, 118);
    g.save();
    g.translate(w - 40, h - 70);
    g.rotate(Math.PI);
    g.font = "bold 58px Georgia, serif";
    g.fillText(rank, 0, 0);
    g.font = "48px Georgia, serif";
    g.fillText(suit, 0, -48);
    g.restore();
    g.font = "150px Georgia, serif";
    g.fillText(suit, w / 2, h / 2 + 52);
  });
}
const cardBack = canvasTex(256, 358, (g, w, h) => {
  g.fillStyle = "#fbfaf6";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#1d3f8f";
  g.fillRect(14, 14, w - 28, h - 28);
  g.strokeStyle = "rgba(255,255,255,0.35)";
  g.lineWidth = 3;
  for (let i = -h; i < w + h; i += 18) {
    g.beginPath();
    g.moveTo(i, 14);
    g.lineTo(i + h, h);
    g.stroke();
    g.beginPath();
    g.moveTo(i, h - 14);
    g.lineTo(i + h, 0);
    g.stroke();
  }
});
const cardEdge = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.6 });
const backMat = new THREE.MeshStandardMaterial({ map: cardBack, roughness: 0.45 });

const feltTex = canvasTex(1024, 1024, (g, w, h) => {
  g.fillStyle = "#0d5c3b";
  g.fillRect(0, 0, w, h);
  const img = g.getImageData(0, 0, w, h);
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (Math.random() - 0.5) * 16;
    img.data[i] += n;
    img.data[i + 1] += n;
    img.data[i + 2] += n;
  }
  g.putImageData(img, 0, 0);
});
feltTex.wrapS = feltTex.wrapT = THREE.RepeatWrapping;
feltTex.repeat.set(3, 3);

const rollerTex = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = "#f2d33c";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#b89818";
  for (let x = 0; x < w; x += 32) g.fillRect(x, 0, 10, h);
});

// card identities (rank + suit): c01..c07 first round S1..S7, c08 dealer's up card, c09..c15 second round, c16 hole card
const CARD_LABEL = {
  c01: "4♣", c02: "6♠", c03: "Q♦", c04: "9♥", c05: "K♥", c06: "9♦", c07: "5♥", c08: "6♦",
  c09: "J♥", c10: "3♦", c11: "2♣", c12: "8♣", c13: "7♣", c14: "Q♠", c15: "3♣", c16: "10♣",
};

// ------------------------------------------------------------------ table (visual only; the physics felt is the plane z = 0)
function buildTable() {
  const g = new THREE.Group();
  const shape = new THREE.Shape();
  const R = 0.98;
  shape.moveTo(-R, -0.12);
  shape.absarc(0, -0.12, R, Math.PI, 0, true);
  shape.lineTo(R, -0.12);
  shape.lineTo(-R, -0.12);
  const felt = new THREE.Mesh(
    new THREE.ExtrudeGeometry(shape, { depth: 0.03, bevelEnabled: false, curveSegments: 96 }),
    new THREE.MeshStandardMaterial({ map: feltTex, roughness: 0.95 }),
  );
  felt.position.z = -0.03;
  felt.receiveShadow = true;
  g.add(felt);
  // padded rail
  const rail = new THREE.Mesh(
    new THREE.TorusGeometry(R + 0.03, 0.04, 20, 120, Math.PI),
    new THREE.MeshStandardMaterial({ color: 0x3b2416, roughness: 0.55 }),
  );
  rail.position.set(0, -0.12, 0.0);
  rail.castShadow = rail.receiveShadow = true;
  g.add(rail);
  // dealer-side apron
  const apron = new THREE.Mesh(
    new THREE.BoxGeometry(2 * R + 0.14, 0.08, 0.06),
    new THREE.MeshStandardMaterial({ color: 0x2a1a10, roughness: 0.6 }),
  );
  apron.position.set(0, -0.16, -0.02);
  g.add(apron);
  // betting spots S1..S7 (radius 0.62 around the dealer origin)
  const ringMat = new THREE.MeshBasicMaterial({ color: 0xe9e2c6, transparent: true, opacity: 0.55 });
  [-69, -46, -23, 0, 23, 46, 69].forEach((deg, i) => {
    const th = (deg * Math.PI) / 180;
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.068, 0.072, 64), ringMat);
    ring.position.set(Math.sin(th) * 0.64, Math.cos(th) * 0.64, 0.0004);
    g.add(ring);
    const lab = document.createElement("div");
    lab.className = "spot";
    lab.textContent = `S${i + 1}`;
    const o = new CSS2DObject(lab);
    o.position.set(Math.sin(th) * 0.755, Math.cos(th) * 0.755, 0.001);
    g.add(o);
  });
  // dealer's card zone
  const zone = new THREE.Mesh(new THREE.RingGeometry(0.155, 0.158, 64, 1, 0, Math.PI * 2), ringMat);
  zone.position.set(0.04, 0.42, 0.0004);
  zone.scale.set(1, 0.42, 1);
  g.add(zone);
  return g;
}
world.add(buildTable());

// ------------------------------------------------------------------ physics geoms -> meshes
const MAT = {};
function mat(key, make) {
  return MAT[key] || (MAT[key] = make());
}
const std = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.1, ...extra });

const STYLE = {
  plate: () => mat("cfrp", () => std(0x1d1f24, { roughness: 0.35, metalness: 0.3 })),
  alu: () => mat("alu", () => std(0xb8bcc4, { metalness: 0.8, roughness: 0.3 })),
  alu2: () => mat("alu2", () => std(0x8a9099, { metalness: 0.7, roughness: 0.35 })),
  coil: () => mat("coil", () => std(0x9aa2ad, { metalness: 0.75, roughness: 0.25 })),
  rod: () => mat("rod", () => std(0xd8dade, { metalness: 0.9, roughness: 0.2 })),
  pad: () => mat("pad", () => std(0x2a2c31, { roughness: 0.8 })),
  dark: () => mat("servo", () => std(0x22252b, { roughness: 0.4 })),
  finger: () => mat("finger", () => std(0x3c8dde, { roughness: 0.35, metalness: 0.3 })),
  floor: () => mat("scoop", () => std(0xd98a2b, { roughness: 0.4, transparent: true, opacity: 0.82 })),
  wall: () => mat("wall", () => std(0xd98a2b, { roughness: 0.4, transparent: true, opacity: 0.3, depthWrite: false })),
  presser: () => mat("presser", () => std(0xb04fd6, { roughness: 0.4, transparent: true, opacity: 0.55, depthWrite: false })),
  lip: () => mat("lip", () => std(0xffffff, { roughness: 0.25, emissive: 0xffffff, emissiveIntensity: 0.35 })),
  roller: () => mat("roller", () => std(0xffffff, { map: rollerTex, roughness: 0.9 })),
  feeder: () => mat("feeder", () => std(0x56c271, { roughness: 0.6 })),
  shoe: () => mat("shoe", () => std(0x2b2f36, { roughness: 0.35, metalness: 0.2, transparent: true, opacity: 0.88 })),
  bin: () => mat("bin", () => std(0x5a3b22, { roughness: 0.6, transparent: true, opacity: 0.9 })),
};

function styleFor(name) {
  if (name.endsWith("_stack")) return null; // drawn as card stacks below
  if (name.startsWith("cass") || name === "rail") return STYLE.shoe();
  if (name.startsWith("bin_")) return STYLE.bin();
  if (name === "coil") return STYLE.coil();
  if (name === "rod") return STYLE.rod();
  if (name === "pad_g") return STYLE.pad();
  if (name === "hood") return mat("hood", () => std(0x15171b, { roughness: 0.6 }));
  if (name.startsWith("finger")) return STYLE.finger();
  if (name.startsWith("wall_")) return STYLE.wall();
  if (name.startsWith("floor") || name === "back") return STYLE.floor();
  if (name.startsWith("presser")) return STYLE.presser();
  if (name === "roller_g" || name === "guide_g") return STYLE.roller();
  if (name === "feeder_g") return STYLE.feeder();
  if (["flange", "bracket_l", "bracket_r", "flip_bracket", "feed_rail"].includes(name)) return STYLE.alu();
  if (name === "manifold") return STYLE.alu2();
  if (["servo", "servo_f", "motor", "feed_motor", "horn"].includes(name)) return STYLE.dark();
  return STYLE[name] ? STYLE[name]() : std(0x888888);
}

function geomMesh(gm) {
  let geo;
  const [a, b, c] = gm.size;
  if (gm.type === "box") geo = new THREE.BoxGeometry(2 * a, 2 * b, 2 * c);
  else if (gm.type === "cylinder") {
    geo = new THREE.CylinderGeometry(a, a, 2 * b, 40, 1);
    geo.rotateX(Math.PI / 2); // three cylinders run along y, MuJoCo's along z
  } else return null;
  const m = styleFor(gm.name);
  if (!m) return null;
  if (gm.name === "lip") geo.scale(1, 1, 6); // 0.2 mm edge drawn 1.2 mm thick so it is visible
  const mesh = new THREE.Mesh(geo, m);
  mesh.position.set(...gm.pos);
  mesh.quaternion.set(gm.quat[1], gm.quat[2], gm.quat[3], gm.quat[0]);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  mesh.name = gm.name;
  return mesh;
}

const bodies = {};
const geomByName = {};
META.tracked.forEach((n) => {
  const g = new THREE.Group();
  g.name = n;
  world.add(g);
  bodies[n] = g;
});
bodies.world = world;

const SKIP = new Set(["felt", "quill"]);
DATA.geoms.forEach((gm) => {
  if (SKIP.has(gm.name)) return;
  if (/^c\d\d_g$/.test(gm.name)) return; // cards get textured meshes below
  const mesh = geomMesh(gm);
  if (!mesh) return;
  (bodies[gm.body] || world).add(mesh);
  geomByName[gm.name] = mesh;
});

// cards: +z face of the box is the printed face
DATA.geoms.filter((g) => /^c\d\d_g$/.test(g.name)).forEach((gm) => {
  const [a, b, c] = gm.size;
  const body = gm.body;
  const faceMat = new THREE.MeshStandardMaterial({ map: cardFace(CARD_LABEL[body] || "2♥"), roughness: 0.45 });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(2 * a, 2 * b, Math.max(2 * c, 0.0004)),
    [cardEdge, cardEdge, cardEdge, cardEdge, faceMat, backMat]);
  mesh.castShadow = mesh.receiveShadow = true;
  bodies[body].add(mesh);
});

// the two shoe cassettes' static stacks: card edges with a face on top, carried by the shuttle
{
  const edges = canvasTex(64, 256, (g, w, h) => {
    for (let y = 0; y < h; y += 2) {
      g.fillStyle = y % 4 ? "#ece8dc" : "#d6d0c2";
      g.fillRect(0, y, w, 2);
    }
  });
  const em = new THREE.MeshStandardMaterial({ map: edges, roughness: 0.7 });
  [["cassA_stack", "J♦"], ["cassB_stack", "A♠"]].forEach(([name, face]) => {
    const st = DATA.geoms.find((g) => g.name === name);
    const [a, b, c] = st.size;
    const top = new THREE.MeshStandardMaterial({ map: cardFace(face), roughness: 0.45 });
    const stack = new THREE.Mesh(new THREE.BoxGeometry(2 * a, 2 * b, 2 * c), [em, em, em, em, top, em]);
    stack.position.set(...st.pos);
    stack.receiveShadow = true;
    (bodies[st.body] || world).add(stack);
  });
}

// pad rim (orange foam lip) and vacuum glow, children of the pad body
let padGlow;
{
  const pad = DATA.geoms.find((g) => g.name === "pad_g");
  const [a, b, c] = pad.size;
  const rim = new THREE.Mesh(new THREE.BoxGeometry(2 * a + 0.002, 2 * b + 0.002, 0.0015), std(0xff7a1a, { roughness: 0.7 }));
  rim.position.set(pad.pos[0], pad.pos[1], pad.pos[2] - c + 0.00075);
  rim.castShadow = true;
  bodies.pad.add(rim);
  padGlow = new THREE.Mesh(
    new THREE.BoxGeometry(2 * a + 0.012, 2 * b + 0.012, 0.0012),
    new THREE.MeshBasicMaterial({ color: 0x38e1ff, transparent: true, opacity: 0, depthWrite: false }),
  );
  padGlow.position.set(pad.pos[0], pad.pos[1], pad.pos[2] + c + 0.004);
  bodies.pad.add(padGlow);
  // vacuum hose from the manifold to the coil (visual)
  const hoseMat = std(0x2f6fd6, { roughness: 0.5, transparent: true, opacity: 0.9 });
  const curve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.05, -0.04, 0.016), new THREE.Vector3(0.03, -0.035, 0.04), new THREE.Vector3(0.0, -0.016, 0.03),
  ]);
  bodies.tool.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.0025, 8), hoseMat));
}
// clamp glow on the fingers while they hold a card
const clampGlow = new THREE.Mesh(
  new THREE.BoxGeometry(0.03, 0.024, 0.004),
  new THREE.MeshBasicMaterial({ color: 0xffd23c, transparent: true, opacity: 0, depthWrite: false }),
);
clampGlow.position.set(0, -0.009, 0);
bodies.rotor.add(clampGlow);

// ------------------------------------------------------------------ SCARA arm (visual): base behind the dealer
const arm = new THREE.Group();
world.add(arm);
const ARM = { base: [0, -0.06], l1: 0.425, l2: 0.425, top: 0.46 };
{
  const m = std(0xe8e9ec, { roughness: 0.4, metalness: 0.15, transparent: true, opacity: 0.28, depthWrite: false });
  const col = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, ARM.top, 40), m);
  col.rotation.x = Math.PI / 2;
  col.position.set(ARM.base[0], ARM.base[1], ARM.top / 2 - 0.03);
  col.castShadow = false;
  arm.add(col);
  const link = () => {
    const g = new THREE.Group();
    const bar = new THREE.Mesh(new THREE.BoxGeometry(1, 0.09, 0.06), m);
    bar.position.x = 0.5;
    bar.castShadow = false;
    g.add(bar);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.07, 32), m);
    cap.rotation.x = Math.PI / 2;
    g.add(cap);
    return g;
  };
  arm.userData.l1 = link();
  arm.userData.l2 = link();
  arm.add(arm.userData.l1, arm.userData.l2);
  arm.userData.quill = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 1, 20), std(0xc9ccd2, { metalness: 0.9, roughness: 0.2, transparent: true, opacity: 0.5 }));
  arm.userData.quill.rotation.x = Math.PI / 2;
  arm.userData.quill.castShadow = true;
  arm.add(arm.userData.quill);
}
function updateArm(tool) {
  const [bx, by] = ARM.base;
  const dx = tool.x - bx;
  const dy = tool.y - by;
  const d = Math.min(Math.hypot(dx, dy), ARM.l1 + ARM.l2 - 1e-4);
  const a = Math.atan2(dy, dx);
  const k = Math.acos((ARM.l1 * ARM.l1 + d * d - ARM.l2 * ARM.l2) / (2 * ARM.l1 * d));
  const th1 = a - k; // elbow on the right-hand side (outboard)
  const ex = bx + ARM.l1 * Math.cos(th1);
  const ey = by + ARM.l1 * Math.sin(th1);
  const th2 = Math.atan2(tool.y - ey, tool.x - ex);
  const z = ARM.top - 0.03;
  const { l1, l2, quill } = arm.userData;
  l1.position.set(bx, by, z);
  l1.rotation.set(0, 0, th1);
  l1.scale.set(ARM.l1, 1, 1);
  l1.children[1].scale.set(1 / ARM.l1, 1, 1);
  l2.position.set(ex, ey, z - 0.065);
  l2.rotation.set(0, 0, th2);
  l2.scale.set(ARM.l2, 1, 1);
  l2.children[1].scale.set(1 / ARM.l2, 1, 1);
  const len = Math.max(0.01, z - 0.065 - tool.z);
  quill.position.set(tool.x, tool.y, tool.z + len / 2);
  quill.scale.set(1, len, 1);
}

// ------------------------------------------------------------------ labels
const labels = [];
function label(parent, text, pos, cls = "", key = "") {
  const el = document.createElement("div");
  el.className = `tag ${cls}`;
  el.innerHTML = text;
  const o = new CSS2DObject(el);
  o.position.set(...pos);
  o.userData.key = key;
  parent.add(o);
  labels.push(o);
  return o;
}
label(bodies.pad, "Vakum pedi 50×64", [0, -0.05, 0.0], "", "pad");
label(bodies.tool, "Voice-coil Z", [0.03, -0.04, 0.03], "", "coil");
label(bodies.feed, "Lineer besleme 12 mm", [0, 0.03, 0.03], "", "feed");
label(bodies.rotor, "Çevirme servosu 180°", [0, 0.02, 0.012], "", "servo_f");
label(bodies.finger_up, "Yaylı parmak 2 N", [0, -0.02, 0.008], "accent", "finger");
label(bodies.scoop, "Faraş", [-0.06, 0.09, 0.0], "", "scoop");
label(bodies.scoop, "PTFE bıçak", [-0.125, -0.06, -0.04], "accent", "lip");
label(bodies.roller, "Köpük giriş silindiri", [0, 0.085, 0.012], "", "roller");
label(bodies.guide, "Bastırma silindiri", [0, -0.07, 0.01], "", "guide");
label(bodies.feeder, "Alt besleme silindiri", [0, 0.06, -0.01], "", "feeder");
label(bodies.presser, "Baskı plakası", [0, -0.06, 0.01], "", "presser");
label(bodies.scoop, "Oturak + arka duvar", [-0.02, 0.06, -0.01], "", "seat");
label(bodies.carriage, "Kaset A", [0, -0.07, 0.05], "", "shoe");
label(bodies.carriage, "Kaset B", [0.105, -0.07, 0.05], "", "shoe");
label(world, "Atık kutusu", [0.45, -0.05, 0.1], "", "bin");
label(bodies.c16, "Hole card", [0, -0.05, 0.005], "card", "hole");
label(bodies.c08, "Açık kart", [0, -0.05, 0.005], "card", "up");
const vacTag = label(bodies.pad, "VAKUM −20 kPa", [0, 0.05, 0.0], "vac", "vac");
// labels shown per step (keys), so each step names only the parts that act in it
const STEP_LABELS = [
  ["pad", "coil", "feed", "servo_f", "finger", "shoe"], // 1 deal
  ["feed", "servo_f", "finger", "pad", "hole"], // 2 hole card flipped in flight
  ["feed", "servo_f", "finger", "hole"], // 3 reveal
  ["scoop", "lip", "roller", "guide", "feeder", "presser", "seat"], // 4 deploy
  ["lip", "roller", "presser", "hole", "up"], // 5 middle pass
  ["scoop", "seat"], // 6 to the arc
  ["lip", "roller", "guide", "feeder", "presser"], // 7 sweep
  ["bin", "roller", "feeder"], // 8 dump
  ["shoe"], // 9 shoe change
];
function updateLabels(k) {
  const keys = new Set(STEP_LABELS[Math.min(k, STEP_LABELS.length - 1)]);
  labels.forEach((o) => {
    if (o !== vacTag) o.visible = keys.has(o.userData.key);
  });
}

// ------------------------------------------------------------------ playback
const nb = META.tracked.length;
const fps = META.fps;
const q0 = new THREE.Quaternion();
const q1 = new THREE.Quaternion();
function frameAt(t) {
  const x = Math.min(Math.max(t * fps - 1, 0), FRAMES.length - 1.0001);
  const i = Math.floor(x);
  return [FRAMES[i], FRAMES[Math.min(i + 1, FRAMES.length - 1)], x - i];
}
function applyTime(t) {
  const [fa, fb, u] = frameAt(t);
  for (let k = 0; k < nb; k++) {
    const a = fa.b[k];
    const b = fb.b[k];
    const g = bodies[META.tracked[k]];
    g.position.set(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u);
    q0.set(a[4], a[5], a[6], a[3]);
    q1.set(b[4], b[5], b[6], b[3]);
    g.quaternion.slerpQuaternions(q0, q1, u);
  }
  const c = u < 0.5 ? fa.c : fb.c;
  const tool = bodies.tool.position;
  updateArm(tool);
  const on = c.vacuum > 0.5;
  padGlow.material.opacity = on ? 0.55 + 0.25 * Math.sin(performance.now() / 120) : 0;
  clampGlow.material.opacity = c.clamp > 0.5 ? 0.6 : 0;
  vacTag.visible = on;
  instruments(c, t);
  return c;
}

// ------------------------------------------------------------------ UI
const $ = (id) => document.getElementById(id);
const stepsEl = $("steps");
const steps = CAPS.map((c, i) => {
  const li = document.createElement("li");
  li.innerHTML = `<b>${c.title}</b>`;
  li.onclick = () => {
    seek(c.t0 + 0.01);
    playing = true;
    autoCam = true;
    syncButtons();
  };
  stepsEl.appendChild(li);
  return li;
});
const scrub = $("scrub");
scrub.max = DURATION;
const marks = $("marks");
CAPS.forEach((c) => {
  const m = document.createElement("span");
  m.style.left = `${(c.t0 / DURATION) * 100}%`;
  marks.appendChild(m);
});

function instruments(c, t) {
  $("i-vac").textContent = c.vacuum > 0.5 ? "AÇIK" : "kapalı";
  $("i-vac").className = c.vacuum > 0.5 ? "on" : "";
  $("i-pad").textContent = `${(c.pad * 1000).toFixed(1)} mm`;
  $("i-feed").textContent = `${(c.feed * 1000).toFixed(1)} mm`;
  $("i-flip").textContent = `${Math.round((c.flip * 180) / Math.PI)}°`;
  $("i-clamp").textContent = c.clamp > 0.5 ? "kart tutuyor" : "boş";
  $("i-clamp").className = c.clamp > 0.5 ? "on" : "";
  $("i-scoop").textContent = `${((c.scoop * 180) / Math.PI).toFixed(0)}°`;
  $("i-roll").textContent = `${Math.round((Math.abs(c.roller) * 60) / (2 * Math.PI))} dev/dk`;
  $("i-time").textContent = `${t.toFixed(2)} s`;
}

let activeStep = -1;
function captionAt(t) {
  let k = 0;
  CAPS.forEach((c, i) => {
    if (t >= c.t0) k = i;
  });
  if (k !== activeStep) {
    activeStep = k;
    steps.forEach((li, i) => li.classList.toggle("active", i === k));
    $("cap-title").textContent = CAPS[k].title;
    $("cap-text").textContent = CAPS[k].text;
    steps[k].scrollIntoView({ block: "nearest" });
    updateLabels(k);
  }
  return k;
}

let t = Number(params.get("t") || 0);
let playing = !params.has("t");
let speed = Number(params.get("speed") || 0.25); // real time is too fast to follow: 0.25x by default
let autoCam = params.get("cam") !== "free";
let showLabels = params.get("labels") !== "0";

function syncButtons() {
  $("play").textContent = playing ? "❚❚" : "▶";
  $("auto").classList.toggle("on", autoCam);
  $("lab").classList.toggle("on", showLabels);
  labelRenderer.domElement.classList.toggle("hide", !showLabels);
}
function seek(v) {
  t = Math.min(Math.max(v, 0), DURATION);
  snapCam = true;
}
$("play").onclick = () => {
  if (t >= DURATION - 0.01) seek(0);
  playing = !playing;
  syncButtons();
};
$("speed").onchange = (e) => (speed = Number(e.target.value));
scrub.oninput = () => {
  seek(Number(scrub.value));
  playing = false;
  syncButtons();
};
$("auto").onclick = () => {
  autoCam = !autoCam;
  snapCam = true;
  syncButtons();
};
$("lab").onclick = () => {
  showLabels = !showLabels;
  syncButtons();
};
$("armt").onclick = (e) => {
  arm.visible = !arm.visible;
  e.target.classList.toggle("on", arm.visible);
};
document.querySelectorAll("[data-view]").forEach((b) => {
  b.onclick = () => {
    autoCam = false;
    syncButtons();
    viewPreset(b.dataset.view);
  };
});
controls.addEventListener("start", () => {
  if (autoCam) {
    autoCam = false;
    syncButtons();
  }
});
addEventListener("keydown", (e) => {
  if (e.code === "Space") {
    e.preventDefault();
    $("play").click();
  }
  if (e.code === "ArrowRight") seek(t + 1);
  if (e.code === "ArrowLeft") seek(t - 1);
});

// physics report
{
  const ul = $("checks");
  DATA.checks.forEach((c) => {
    const li = document.createElement("li");
    li.className = c.ok ? "ok" : "bad";
    li.innerHTML = `<span>${c.ok ? "✓" : "✗"}</span><div><b>${c.name}</b><small>${c.detail}</small></div>`;
    ul.appendChild(li);
  });
  const passed = DATA.checks.filter((c) => c.ok).length;
  $("check-sum").textContent = `${passed}/${DATA.checks.length} geçti`;
  $("check-sum").className = passed === DATA.checks.length ? "ok" : "bad";
  $("meta").textContent = `MuJoCo ${META.mujoco || ""} · Δt ${(META.timestep * 1000).toFixed(2)} ms · kayıt gerçek zamanlı, ${META.fps} kare/s`;
}

// ------------------------------------------------------------------ camera
// views in physics coordinates: [camera position, look-at]
const VIEWS = {
  genel: [[0.15, -0.75, 0.75], [0.12, 0.38, 0.0]],
  ust: [[0.08, 0.35, 1.55], [0.08, 0.36, 0.0]],
  oyuncu: [[0.0, 1.35, 0.55], [0.05, 0.35, 0.03]],
};
function viewPreset(name) {
  if (name === "arac") {
    autoCam = true;
    camMode = "tool";
    syncButtons();
    return;
  }
  const [p, l] = VIEWS[name];
  camGoal.pos.copy(P(...p));
  camGoal.look.copy(P(...l));
  snapCam = false;
  flying = true;
}
// per-step automatic shots: offset from a target (physics); "tool" follows the end effector
const SHOTS = [
  { at: [0.05, 0.40, 0.03], off: [0.30, -0.62, 0.45] }, // 1 deal: shoe and spots
  { follow: "rotor", off: [0.16, 0.10, 0.05], look: [0, -0.03, 0] }, // 2 hole card flipped by the fingers
  { follow: "rotor", off: [0.14, -0.16, 0.06], look: [0, -0.03, 0] }, // 3 reveal
  { follow: "tool", off: [0.24, -0.30, 0.03], look: [-0.10, 0, -0.03] }, // 4 scoop deploy
  { follow: "lip", ahead: 0.24, side: 0.14, up: 0.08 }, // 5 middle pass
  { at: [-0.2, 0.35, 0.03], off: [0.10, -0.55, 0.30] }, // 6 to the arc start
  { follow: "lip", ahead: 0.26, side: 0.13, up: 0.08 }, // 7 sweep, looking into the mouth
  { at: [0.45, -0.05, 0.10], off: [0.30, -0.30, 0.18] }, // 8 dump
  { at: [0.05, 0.25, 0.05], off: [0.25, -0.30, 0.20] }, // 9 shoe change
];
let camMode = "steps";
const LIP = META.section.floor[0].map((v) => v / 1000); // lip in the scoop frame (x, z)
let snapCam = true;
let flying = false;
const camGoal = { pos: new THREE.Vector3(), look: new THREE.Vector3() };
const tmp = new THREE.Vector3();

function shotGoal(k) {
  const s = camMode === "tool" ? { follow: "tool", off: [0.22, -0.32, 0.2] } : SHOTS[Math.min(k, SHOTS.length - 1)];
  let at;
  if (s.follow === "lip") {
    // camera ahead of the scoop mouth, a little to the side, near lip height
    const sc = bodies.scoop;
    const lip = new THREE.Vector3(LIP[0], 0, LIP[1]).applyQuaternion(sc.quaternion).add(sc.position);
    const mouth = new THREE.Vector3(-1, 0, 0).applyQuaternion(sc.quaternion);
    mouth.z = 0;
    mouth.normalize();
    const side = new THREE.Vector3(-mouth.y, mouth.x, 0);
    const cam = lip.clone().addScaledVector(mouth, s.ahead).addScaledVector(side, s.side);
    cam.z = lip.z + s.up;
    camGoal.look.copy(P(lip.x, lip.y, lip.z + 0.01));
    camGoal.pos.copy(P(cam.x, cam.y, cam.z));
    return;
  }
  if (s.follow) {
    const tp = bodies[s.follow].position; // physics coords inside world
    at = [tp.x + (s.look?.[0] || 0), tp.y + (s.look?.[1] || 0), tp.z + (s.look?.[2] || 0)];
  } else at = s.at;
  camGoal.look.copy(P(...at));
  camGoal.pos.copy(P(at[0] + s.off[0], at[1] + s.off[1], at[2] + s.off[2]));
}

function updateCamera(k, dt) {
  if (autoCam) {
    shotGoal(k);
    flying = true;
  }
  if (!flying) return;
  const a = snapCam ? 1 : 1 - Math.exp(-dt * 2.2);
  camera.position.lerp(camGoal.pos, a);
  controls.target.lerp(camGoal.look, a);
  if (snapCam) snapCam = false;
  if (!autoCam && camera.position.distanceTo(camGoal.pos) < 0.002) flying = false;
}

// ------------------------------------------------------------------ main loop
function resize() {
  const w = host.clientWidth;
  const h = host.clientHeight;
  renderer.setSize(w, h);
  labelRenderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();
syncButtons();

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (playing) {
    t += dt * speed;
    if (t >= DURATION) {
      t = DURATION;
      playing = false;
      syncButtons();
    }
  }
  scrub.value = t;
  applyTime(t);
  const k = captionAt(t);
  updateCamera(k, dt);
  controls.update();
  renderer.render(scene, camera);
  labelRenderer.render(scene, camera);
  requestAnimationFrame(loop);
}
applyTime(t);
captionAt(t);
updateCamera(activeStep, 1);
requestAnimationFrame(loop);
window.__viewer = { seek, get t() { return t; } };
