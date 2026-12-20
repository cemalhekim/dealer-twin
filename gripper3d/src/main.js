// 3D viewer for the dealer EOAT: plays back a MuJoCo recording (physics/run_scenario.py).
// Physics frame: x right, y towards the players, z up (metres). three.js is y-up, so every
// physics object lives in `world`, rotated -90 deg about x.
import { assembly, scara } from "./hardware.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

import { passiveAssembly } from "./passive.js";
const DATA = window.SCENARIO;
const META = DATA.meta;
const FRAMES = DATA.frames;
const CAPS = DATA.captions;
const DURATION = META.duration;
const params = new URLSearchParams(location.search);

// ------------------------------------------------------------------ renderer, scene, camera
const host = document.getElementById("view");
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.85;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
host.appendChild(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.domElement.className = "labels";
host.appendChild(labelRenderer.domElement);

const scene = new THREE.Scene();

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.95;
const rimLight = new THREE.DirectionalLight(0xc8dfff, 1.25);
rimLight.position.set(-1, 1, -1.7);
scene.add(rimLight);

const camera = new THREE.PerspectiveCamera(38, 1, 0.009, 20);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;

const sun = new THREE.DirectionalLight(0xfff4de, 1.5);
sun.position.set(0.6, 2.2, 0.9);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -1.1, right: 1.1, top: 1.1, bottom: -1.1, near: 0.5, far: 4 });
sun.shadow.bias = -0.0004;
scene.add(sun, new THREE.HemisphereLight(0xdfe8ff, 0x20301f, 0.25));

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
    for (let i = 0; i < 2; i++) {
      g.save();
      if (i) {
        g.translate(w, h);
        g.rotate(Math.PI);
      }
      g.font = "900 84px Helvetica";
      g.fillText(rank, 49, 80, 86);
      g.font = "bold 60px Georgia";
      g.fillText(suit, 49, 133);
      g.restore();
    }
    const n = Number(rank);
    if (n >= 2 && n <= 10) {
      const rows = n <= 3 ? n : n <= 5 ? 2 : n <= 8 ? 3 : 4;
      const xs = n <= 3 ? [128] : [106, 150];
      g.font = "48px Georgia, serif";
      function pip(x, y) {
        g.save();
        g.translate(x, y);
        if (y > 180) g.rotate(Math.PI);
        g.fillText(suit, 0, 16);
        g.restore();
      }
      for (const x of xs) for (let i = 0; i < rows; i++) pip(x, 65 + (i * 228) / (rows - 1));
      if (n === 5 || n === 9) pip(128, 179);
      if (n === 7 || n === 8 || n === 10) pip(128, 115);
      if (n === 8 || n === 10) pip(128, 243);
    } else {
      g.font = "128px Georgia";
      g.fillText(suit, 128, 220);
    }
  });
}
const cardBack = canvasTex(256, 358, (g, w, h) => {
  g.fillStyle = "#fbfaf6";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#ab1534";
  g.fillRect(14, 14, w - 28, h - 28);
  g.save();
  g.beginPath();
  g.rect(18, 18, w - 36, h - 36);
  g.clip();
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
  g.restore();
  g.strokeStyle = "#f1e4be";
  g.lineWidth = 2;
  g.strokeRect(21, 21, w - 42, h - 42);
  g.translate(w / 2, h / 2);
  for (const s of [-1, 1]) {
    g.save();
    g.translate(0, s * 58);
    for (let i = 0; i < 16; i++) {
      g.rotate(Math.PI / 8);
      g.beginPath();
      g.ellipse(0, 0, 22, 55, 0, 0, Math.PI * 2);
      g.stroke();
    }
    g.restore();
  }
});
const cardEdge = new THREE.MeshStandardMaterial({ color: 0xf2efe6, roughness: 0.6 });
const backMat = new THREE.MeshBasicMaterial({ map: cardBack, toneMapped: false });

const feltTex = canvasTex(1024, 1024, (g, w, h) => {
  g.fillStyle = "#490320";
  g.fillRect(0, 0, w, h);
  const img = g.getImageData(0, 0, w, h);
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (Math.random() - 0.5) * 22;
    img.data[i] += n;
    img.data[i + 1] += n;
    img.data[i + 2] += n;
  }
  g.putImageData(img, 0, 0);
});
feltTex.wrapS = feltTex.wrapT = THREE.RepeatWrapping;
feltTex.repeat.set(3, 3);

const rollerTex = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = "#cf5723";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#8e3915";
  for (let x = 0; x < w; x += 64) g.fillRect(x, 0, 3, h);
});

const ROUND = META.marks;
const CARD_LABEL = ROUND.labels;
const HOLE = 15;
const printedCards = [];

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
    new THREE.MeshStandardMaterial({ map: feltTex, roughness: 0.97, bumpMap: feltTex, bumpScale: 0.00012 }),
  );
  felt.position.z = -0.03;
  felt.receiveShadow = true;
  g.add(felt);
  // padded rail
  const rail = new THREE.Mesh(
    new THREE.TorusGeometry(R + 0.03, 0.04, 20, 120, Math.PI),
    new THREE.MeshStandardMaterial({ color: 0xd3af90, roughness: 0.55 }),
  );
  rail.position.set(0, -0.12, 0.0);
  rail.castShadow = rail.receiveShadow = true;
  g.add(rail);
  for (const [radius, z] of [
    [0.978, 0.022],
    [1.042, 0.022],
  ]) {
    const seam = new THREE.Mesh(
      new THREE.TorusGeometry(radius, 0.0017, 8, 180, Math.PI),
      new THREE.MeshStandardMaterial({ color: 0xc19654, metalness: 0.63, roughness: 0.34 }),
    );
    seam.position.set(0, -0.12, z + 0.003);
    g.add(seam);
  }
  // dealer-side apron
  const apron = new THREE.Mesh(
    new THREE.BoxGeometry(2 * R + 0.14, 0.08, 0.06),
    new THREE.MeshStandardMaterial({ color: 0xd3af90, roughness: 0.6 }),
  );
  apron.position.set(0, -0.16, -0.033);
  g.add(apron);
  const print = canvasTex(4096, 2048, (ctx, w, h) => {
    ctx.translate(w / 2, 0);
    ctx.scale(2048, 2048);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    function arc(str, r, angle, size, color, weight = 500) {
      ctx.fillStyle = color;
      // Measure at texture resolution so narrow letters and spaces keep their proportions.
      const pixels = 2048;
      ctx.save();
      ctx.scale(1 / pixels, 1 / pixels);
      ctx.font = `${weight} ${size * pixels}px Helvetica, Arial, sans-serif`;
      const chars = Array.from(str);
      const widths = chars.map((ch) => ctx.measureText(ch).width);
      const total = widths.reduce((a, b) => a + b, 0);
      const radius = r * pixels;
      const scale = Math.min(1, (angle * radius) / (total + size * pixels * 0.045 * (chars.length - 1)));
      const gap = (angle * radius - total * scale) / (chars.length - 1);
      let cursor = (-angle * radius) / 2;
      chars.forEach((ch, i) => {
        const width = widths[i] * scale;
        ctx.save();
        ctx.rotate(-(cursor + width / 2) / radius);
        ctx.scale(scale, 1);
        ctx.fillText(ch, 0, radius);
        ctx.restore();
        cursor += width + gap;
      });
      ctx.restore();
    }
    const gold = "#ffbb65",
      white = "#ffe9de";
    arc("BLACKJACK PAYS 3 TO 2", 0.504, 1.19, 0.029, white, 650);
    arc("Dealer must draw to 16 and stand on all 17s", 0.531, 1.19, 0.018, white);
    arc("♦   INSURANCE PAYS 2 TO 1   ♦", 0.56, 1.12, 0.019, gold, 700);
    ctx.strokeStyle = "#de9166";
    ctx.lineWidth = 0.0011;
    for (const r of [0.545, 0.575]) {
      ctx.beginPath();
      ctx.arc(0, 0, r, Math.PI / 2 - 0.65, Math.PI / 2 + 0.65);
      ctx.stroke();
    }
    for (let i = -3; i <= 3; i++) {
      ctx.save();
      ctx.rotate((i * 23 * Math.PI) / 180);
      ctx.translate(0, 0.745);
      ctx.strokeStyle = "#d99599";
      ctx.beginPath();
      ctx.arc(0, 0, 0.048, 0, 2 * Math.PI);
      ctx.stroke();
      arc("BET BEHIND", 0.063, 1.5, 0.012, white);
      ctx.fillStyle = gold;
      ctx.font = "600 .012px Helvetica";
      ctx.fillText("PP", -0.063, 0);
      ctx.fillText("21+3", 0.071, 0);
      ctx.restore();
    }
  });
  const ink = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 1),
    new THREE.MeshBasicMaterial({ map: print, transparent: true, depthWrite: false, opacity: 0.9 }),
  );
  ink.rotation.z = Math.PI;
  ink.position.set(0, 0.5, 0.00004);
  g.add(ink);
  // Soft contact falloff around the floor mounts, beneath the cast shadows.
  const shade = canvasTex(128, 128, (ctx) => {
    const fade = ctx.createRadialGradient(64, 64, 15, 64, 64, 64);
    fade.addColorStop(0, "#000d");
    fade.addColorStop(1, "#0000");
    ctx.fillStyle = fade;
    ctx.fillRect(0, 0, 128, 128);
  });
  for (const [x, y, w, h] of [
    [0, -0.145, 0.29, 0.25],
    [...META.shoe.pos, 0.158, 0.175],
    [0.45, 0.035, 0.23, 0.25],
  ]) {
    const shadow = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false, opacity: 0.73 }),
    );
    shadow.position.set(x, y, 0.00006);
    g.add(shadow);
  }
  return g;
}
world.add(buildTable());

// ------------------------------------------------------------------ physics geoms -> meshes
const MAT = {};
function mat(key, make) {
  return MAT[key] || (MAT[key] = make());
}
const std = (color, extra = {}) =>
  new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.1, ...extra });

const STYLE = {
  plate: () => mat("cfrp", () => std(0x1d1f24, { roughness: 0.35, metalness: 0.3 })),
  alu: () => mat("alu", () => std(0xb8bcc4, { metalness: 0.8, roughness: 0.3 })),
  alu2: () => mat("alu2", () => std(0x8a9099, { metalness: 0.7, roughness: 0.35 })),
  coil: () => mat("coil", () => std(0x9aa2ad, { metalness: 0.75, roughness: 0.25 })),
  rod: () => mat("rod", () => std(0xd8dade, { metalness: 0.9, roughness: 0.2 })),
  pad: () => mat("pad", () => std(0x2a2c31, { roughness: 0.8 })),
  dark: () => mat("servo", () => std(0x22252b, { roughness: 0.4 })),
  finger: () => mat("finger", () => std(0xc58b49, { roughness: 0.35, metalness: 0.3 })),
  floor: () => mat("scoop", () => std(0x9ca9b4, { roughness: 0.32, metalness: 0.77 })),
  wall: () =>
    mat("wall", () =>
      std(0x9ec9da, { roughness: 0.19, transparent: true, opacity: 0.42, depthWrite: false }),
    ),
  presser: () => mat("presser", () => std(0x697984, { roughness: 0.36, metalness: 0.72 })),
  lip: () =>
    mat("lip", () => std(0xffffff, { roughness: 0.25, emissive: 0xffffff, emissiveIntensity: 0.35 })),
  roller: () => mat("roller", () => std(0xffffff, { map: rollerTex, roughness: 0.9 })),
  feeder: () => mat("feeder", () => std(0x263344, { roughness: 0.6 })),
  shoe: () => mat("shoe", () => std(0x2b2f36, { roughness: 0.35, metalness: 0.2 })),
};

function styleFor(name) {
  if (name === "bin_floor") return std(0x65727a, { roughness: 0.65 });
  if (name.startsWith("bin_") || (name.startsWith("mag_") && name.includes("_wall_")))
    return mat("acrylic", () =>
      std(0xc9f0ff, { opacity: 0.19, transparent: true, depthWrite: false, roughness: 0.08 }),
    );
  if (name.startsWith("mag_")) return STYLE.shoe();

  if (name === "coil") return STYLE.coil();
  if (name === "rod") return STYLE.rod();
  if (name === "pad_g") return STYLE.pad();
  if (name === "hood") return mat("hood", () => std(0x15171b, { roughness: 0.6 }));
  if (name.startsWith("finger")) return STYLE.finger();
  if (name === "back") return STYLE.floor();
  if (name.startsWith("presser")) return STYLE.presser();
  if (name === "roller_g" || name === "guide_g") return STYLE.roller();
  if (name === "feeder_g") return STYLE.feeder();
  if (["flange", "bracket_l", "bracket_r", "flip_bracket", "feed_rail"].includes(name)) return STYLE.alu();
  if (["servo", "servo_f", "motor", "feed_motor", "horn"].includes(name)) return STYLE.dark();
  return STYLE[name] ? STYLE[name]() : std(0x888888);
}

function geomMesh(gm) {
  let geo;
  const [a, b, c] = gm.size;
  if (gm.name === "reserve_stack") {
    // All unplayed cards share the spring plate pose. Print the cut edges at card pitch.
    const count = META.shoe.capacity - META.cards.length;
    const edge = canvasTex(64, count * 4, (g, w, h) => {
      g.fillStyle = "#f8f2e7";
      g.fillRect(0, 0, w, h);
      for (let y = 0; y < h; y += 4) {
        const shade = 0.19 + 0.46 * Math.sin(y * 3.19) ** 2;
        g.fillStyle = y % 208 === 0 ? "#68554a" : `rgba(46,27,19,${shade})`;
        g.fillRect(0, y, w, 2);
      }
    });
    const side = std(0xece3d6, { map: edge, roughness: 0.86 });
    const geo = new THREE.BoxGeometry(2 * a, 2 * b, 2 * c);
    // Box side UVs have different vertical axes. Use local Z for every edge.
    const uv = geo.attributes.uv;
    for (let i = 0; i < 16; i++) uv.setY(i, geo.attributes.position.getZ(i) / (2 * c) + 0.5);
    const stack = new THREE.Mesh(geo, [side, side, side, side, backMat, cardEdge]);
    stack.position.set(...gm.pos);
    stack.castShadow = stack.receiveShadow = true;
    return stack;
  }
  if (gm.type === "box")
    geo = new RoundedBoxGeometry(2 * a, 2 * b, 2 * c, 2, Math.min(0.0015, Math.min(a, b, c) * 0.45));
  else if (gm.type === "cylinder") {
    geo = new THREE.CylinderGeometry(a, a, 2 * b, 40, 1);
    geo.rotateX(Math.PI / 2); // three cylinders run along y, MuJoCo's along z
  } else return null;
  const m = styleFor(gm.name);
  if (!m) return null;
  const mesh = new THREE.Mesh(geo, m);
  mesh.position.set(...gm.pos);
  // Lap the finger skins over the bent tips, leaving contact geometry unchanged.
  if (gm.name === "finger_up_g" || gm.name === "finger_lo") {
    mesh.scale.y = 0.009 / b;
    mesh.position.y = -0.009;
  }
  mesh.quaternion.set(gm.quat[1], gm.quat[2], gm.quat[3], gm.quat[0]);
  if (m === MAT.acrylic) {
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(2 * a, 2 * b, 2 * c)),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.58 }),
    );
    mesh.add(edges);
  }
  mesh.castShadow = !m.transparent;
  mesh.receiveShadow = true;
  mesh.name = gm.name;
  return mesh;
}

const bodies = {};

META.tracked.forEach((n) => {
  const g = new THREE.Group();
  g.name = n;
  world.add(g);
  bodies[n] = g;
});
bodies.world = world;

// Sweep a rounded section along X. All section dimensions are in mm.
// Build separate skins either side of the door pivot so the gap opens with it.
function fairing(parent, material, start, end, section) {
  const vertices = [],
    indices = [],
    steps = Math.ceil(end - start) * 2,
    ring = 24;
  for (let i = 0; i <= steps; i++) {
    const x = i === steps ? end : start + ((end - start) * i) / steps;
    const [y, z, w, h, r] = section(x);
    for (let j = 0; j < ring; j++) {
      const corner = Math.floor(j / 6);
      const a = ((corner + (j % 6) / 5) * Math.PI) / 2;
      const dy = (corner === 0 || corner === 3 ? 1 : -1) * (w - r) + r * Math.cos(a);
      const dz = (corner < 2 ? 1 : -1) * (h - r) + r * Math.sin(a);
      vertices.push(x * 0.001, (y + dy) * 0.001, (z + dz) * 0.001);
      if (i) {
        const p = (i - 1) * ring + j,
          q = (i - 1) * ring + ((j + 1) % ring);
        indices.push(p, q, q + ring, p, q + ring, p + ring);
      }
    }
  }
  for (const [offset, reverse] of [
    [0, true],
    [steps * ring, false],
  ]) {
    const center = vertices.length / 3;
    const x = reverse ? start : end,
      [y, z] = section(x);
    vertices.push(x * 0.001, y * 0.001, z * 0.001);
    for (let j = 0; j < ring; j++) {
      const a = offset + j,
        b = offset + ((j + 1) % ring);
      indices.push(center, reverse ? b : a, reverse ? a : b);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, material);
  mesh.castShadow = !material.transparent;
  mesh.receiveShadow = true;
  parent.add(mesh);
}
function scoopShell() {
  const profile = META.section.floor;
  const [tip] = profile[0],
    [join] = profile[1],
    [throat] = profile[3],
    [rear] = profile.at(-1);
  const knee = tip + 30 * Math.cos((17.7 * Math.PI) / 180);
  const pivot = -82;
  // Quadratic blends keep the rails tangent at both ends of the funnel.
  function bend(t, d) {
    if (t <= -d) return 0;
    return t >= d ? t : (t + d) ** 2 / (4 * d);
  }
  const width = (x) => 75 - (28 * (bend(x - knee, 7) - bend(x - throat, 7))) / (throat - knee);
  function top(x) {
    const i = profile.findIndex(([u], i) => i > 0 && u >= x);
    const [a, b] = profile[i - 1],
      [c, d] = profile[i];
    return b + ((d - b) * (x - a)) / (c - a);
  }
  function roundInset(distance, r) {
    return r - Math.sqrt(Math.max(0, r * r - Math.max(0, r - distance) ** 2));
  }
  const ramp = (x) => [0, top(x) - 2, width(x) - 0.85, 2, 1.35];
  fairing(bodies.scoop, STYLE.lip(), tip, join, (x) => [
    0,
    top(x) - 0.1,
    75 - roundInset(x - tip, 5),
    0.1,
    0.09,
  ]);
  fairing(bodies.scoop, STYLE.floor(), join, pivot, ramp);
  fairing(bodies.trapdoor, STYLE.floor(), pivot, rear, ramp);
  for (const sign of [-1, 1]) {
    const center = (x) => sign * (width(x) + 1.4);
    const round = (x) => roundInset(x - tip, 9) + roundInset(rear - x, 5);
    fairing(bodies.scoop, STYLE.wall(), tip, rear, (x) => {
      const low = Math.max(-22.8, top(x) - 4) + round(x);
      const high = 21 - round(x);
      return [center(x), (low + high) / 2, 1.4, (high - low) / 2, 1.3];
    });
    fairing(bodies.scoop, STYLE.dark(), tip + 1, rear, (x) => [center(x), 20 - round(x), 2, 2, 1.9]);
    fairing(bodies.scoop, STYLE.alu2(), tip + 1, rear, (x) => [
      center(x),
      Math.max(-22.8, top(x) - 4) + round(x) + 1.2,
      1.45,
      1.25,
      1.18,
    ]);
  }
}
scoopShell();

const SKIP = new Set(["felt", "quill", "motor", "feed_motor", "rod"]);
DATA.geoms.forEach((gm) => {
  if (META.passive && (["tool", "pad", "feed", "rotor", "finger_up", "finger_down"].includes(gm.body) || gm.name==="servo")) return;
  if (SKIP.has(gm.name) || /^(wall_|floor[0-9]|fixed_ramp$|lip$)/.test(gm.name)) return;
  if (/^c\d\d_g$/.test(gm.name)) return; // cards get textured meshes below
  const mesh = geomMesh(gm);
  if (!mesh) return;
  (bodies[gm.body] || world).add(mesh);
});

// A single indexed blank shared by the deck. Separate the two printed
// surfaces from the cut edge so the radius does not distort the artwork.
let blank;
function cardBlank(a, b, c) {
  if (blank) return blank;
  const r = 0.003,
    points = [];
  for (let corner = 0; corner < 4; corner++) {
    const x = (corner === 0 || corner === 3 ? 1 : -1) * (a - r);
    const y = (corner < 2 ? 1 : -1) * (b - r);
    for (let i = 0; i <= 7; i++) {
      const angle = (Math.PI / 2) * (corner + i / 7);
      points.push([x + r * Math.cos(angle), y + r * Math.sin(angle)]);
    }
  }
  const n = points.length,
    pos = [],
    uv = [],
    idx = [];
  blank = new THREE.BufferGeometry();
  for (const z of [c, -c]) {
    const base = pos.length / 3,
      start = idx.length;
    pos.push(0, 0, z);
    uv.push(0.5, 0.5);
    points.forEach(([x, y], i) => {
      pos.push(x, y, z);
      uv.push(0.5 + (z > 0 ? x : -x) / (2 * a), 0.5 + y / (2 * b));
      const j = base + 1 + i,
        k = base + 1 + ((i + 1) % n);
      if (z > 0) idx.push(base, j, k);
      else idx.push(base, k, j);
    });
    blank.addGroup(start, n * 3, z > 0 ? 0 : 1);
  }
  const start = idx.length,
    edge = pos.length / 3;
  points.forEach(([x, y], i) => {
    pos.push(x, y, c, x, y, -c);
    uv.push(0, 1, 0, 0);
    const j = edge + i * 2,
      k = edge + ((i + 1) % n) * 2;
    idx.push(j, j + 1, k, k, j + 1, k + 1);
  });
  blank.addGroup(start, 6 * n, 2);
  blank.setIndex(idx);
  blank.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  blank.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  blank.computeVertexNormals();
  return blank;
}

// cards: +z face of the box is the printed face
DATA.geoms
  .filter((g) => /^c\d\d_g$/.test(g.name))
  .forEach((gm) => {
    const [a, b, c] = gm.size;
    const body = gm.body;
    const faceMat = new THREE.MeshBasicMaterial({
      map: cardFace(CARD_LABEL[body] || "2♥"),
      toneMapped: false,
    });
    const mesh = new THREE.Mesh(cardBlank(a, b, c), [faceMat, backMat, cardEdge]);
    mesh.castShadow = mesh.receiveShadow = true;
    bodies[body].add(mesh);
    printedCards.push({ mesh, faceMat, i: META.cards.indexOf(body) });
  });

function presentCards(t) {
  for (const { mesh, faceMat, i } of printedCards)
    mesh.material[0] = t >= (i === HOLE ? ROUND.turn : ROUND.picks[i]) ? faceMat : backMat;
}
let padGlow;
{
  const pad = DATA.geoms.find((g) => g.name === "pad_g");
  const [radius, half] = pad.size;
  const rim = new THREE.Mesh(new THREE.TorusGeometry(radius - 0.00065, 0.0008, 10, 48), std(0xeb7523));
  rim.position.z = pad.pos[2] - half + 0.00065;
  if (!META.passive) bodies.pad.add(rim);
  padGlow = new THREE.Mesh(
    new THREE.TorusGeometry(radius, 0.00045, 8, 48),
    new THREE.MeshBasicMaterial({ color: 0x38e1ff, transparent: true, opacity: 0 }),
  );
  padGlow.position.z = pad.pos[2];
  bodies.pad.add(padGlow);
}
// clamp glow on the fingers while they hold a card
const clampGlow = new THREE.Mesh(
  new THREE.BoxGeometry(0.03, 0.024, 0.004),
  new THREE.MeshBasicMaterial({ color: 0xffd23c, transparent: true, opacity: 0, depthWrite: false }),
);
clampGlow.position.set(0, -0.009, 0);
bodies.rotor.add(clampGlow);

// ------------------------------------------------------------------ SCARA arm (visual): base behind the dealer
const { root: arm, update: updateArm } = scara(world);
const updateHardware = META.passive ? passiveAssembly(bodies,META.section,window.EOAT) : assembly(bodies, META.section);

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
label(bodies.pad, "Vantuz Ø25 mm", [0, -0.05, 0.0], "", "pad");
label(bodies.tool, "Voice-coil Z", [0.03, -0.04, 0.03], "", "coil");
label(bodies.feed, "Lineer besleme 12 mm", [0, 0.03, 0.03], "", "feed");
label(bodies.rotor, "Çevirme servosu 180°", [0, 0.02, 0.012], "", "servo_f");
label(bodies.finger_up, META.passive ? "F3 · pasif çene" : "Yaylı parmak 2 N", [0, -0.02, 0.008], "accent", "finger");
label(bodies.scoop, "Faraş", [-0.06, 0.09, 0.0], "", "scoop");
label(bodies.scoop, "PTFE bıçak", [-0.125, -0.06, -0.04], "accent", "lip");
label(bodies.scoop, "Köpük giriş silindiri", [-0.11, 0.085, 0.003], "", "roller");
label(bodies.scoop, "Bastırma silindiri", [-0.077, -0.07, 0.012], "", "guide");
label(bodies.scoop, "Alt besleme silindiri", [-0.054, 0.06, -0.02], "", "feeder");
label(bodies.presser, "Baskı plakası", [0, -0.06, 0.01], "", "presser");
label(bodies.trapdoor, "Servo alt kapak", [-0.04, 0, -0.02], "accent", "gate");
label(bodies.scoop, "Oturak + arka duvar", [-0.02, 0.06, -0.01], "", "seat");
label(bodies.magazine, "Sabit hazne · 416 kart", [0, -0.065, 0.105], "", "shoe");
label(world, "Atık kutusu", [...META.bin.pos, 0.1], "", "bin");
label(bodies.c16, "Kapalı kart", [0, -0.05, 0.005], "card", "hole");
label(bodies.c08, "Açık kart", [0, -0.05, 0.005], "card", "up");
const vacTag = label(bodies.pad, META.passive ? "VAKUM −35 kPa" : "VAKUM −20 kPa", [0, 0.05, 0.0], "vac", "vac");
// labels shown per step (keys), so each step names only the parts that act in it
const STEP_LABELS = [
  ["pad", "coil", "feed", "servo_f", "finger", "shoe"], // 1 deal
  ["up", "hole"],
  ["up", "hole"],
  ["feed", "servo_f", "finger", "hole"], // 3 reveal
  ["pad", "up"],
  ["up"],
  ["scoop", "lip", "roller", "guide", "feeder", "presser", "seat"],
  ["lip", "roller", "presser", "hole", "up"], // 5 middle pass
  ["scoop", "seat"], // 6 to the arc
  ["lip", "roller", "guide", "feeder", "presser"], // 7 sweep
  ["bin", "gate", "presser"], // 8 dump
  ["shoe"], // 9 return to magazine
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
  const x = Math.min(Math.max(t * fps - 1, 0), FRAMES.length - 1);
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
    q0.set(a[4], a[5], a[6], a[3]).normalize();
    q1.set(b[4], b[5], b[6], b[3]).normalize();
    g.quaternion.slerpQuaternions(q0, q1, u);
  }
  const c = u < 0.5 ? fa.c : fb.c;
  const tool = bodies.tool.position;
  presentCards(t);
  updateArm(tool);
  updateHardware();
  const on = c.vacuum > 0.5;
  padGlow.material.opacity = on ? 0.17 : 0;
  clampGlow.material.opacity = c.clamp > 0.5 ? 0.13 : 0;
  vacTag.visible = on;
  instruments(c, t);
  return c;
}

// ------------------------------------------------------------------ UI
const $ = (id) => document.getElementById(id);
function report(open) {
  $("results").hidden = !open;
  $("report").setAttribute("aria-expanded", String(open));
}
$("report").onclick = () => report($("results").hidden);
$("close").onclick = () => report(false);
const stepsEl = $("steps");
const steps = CAPS.map((c, i) => {
  const li = document.createElement("li");
  li.innerHTML = `<b>${c.title.split(" · ").pop()}</b>`;
  li.onclick = () => {
    camMode = "steps";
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
  const dumping = t >= ROUND.gate_open - 0.25 && t <= ROUND.dump;
  $("scoop-mode").textContent = dumping ? "Alt kapak" : "Faraş açısı";
  const angle = dumping ? bodies.scoop.quaternion.angleTo(bodies.trapdoor.quaternion) : c.scoop;
  $("i-scoop").textContent = `${Math.round((angle * 180) / Math.PI)}°`;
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
    steps[k].scrollIntoView({ block: "nearest", inline: "nearest" });
    updateLabels(k);
  }
  return k;
}

let t = Number(params.get("t") || 0);
let playing = !params.has("t");
let speed = Number(params.get("speed") || 0.25); // real time is too fast to follow: 0.25x by default
let slowMotion = false;
let live = false,
  restoreArm = true;
let autoCam = params.get("cam") !== "free";
let showLabels = params.get("labels") === "1";

function syncButtons() {
  $("slowmo").setAttribute("aria-pressed", String(slowMotion));
  $("play").textContent = playing ? "❚❚" : "▶";
  $("auto").classList.toggle("on", autoCam && camMode === "steps");
  document
    .querySelectorAll("[data-view]")
    .forEach((b) => b.classList.toggle("on", autoCam && camMode === "tool" && b.dataset.view === "arac"));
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
  autoCam = camMode === "tool" || !autoCam;
  camMode = "steps";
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
    if (b.dataset.view === "oyuncu") return broadcast(true);
    autoCam = false;
    syncButtons();
    viewPreset(b.dataset.view);
    b.classList.add("on");
  };
});
controls.addEventListener("start", () => {
  flying = false;
  autoCam = false;
  syncButtons();
});
addEventListener("keydown", (e) => {
  if (e.code === "Escape") live ? broadcast(false) : report(false);
  if (e.code === "Space" && e.target !== $("slowmo")) {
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
  $("meta").textContent =
    `MuJoCo ${META.mujoco || ""} · Δt ${(META.timestep * 1000).toFixed(2)} ms · kayıt gerçek zamanlı, ${META.fps} kare/s`;
}

// ------------------------------------------------------------------ camera
// views in physics coordinates: [camera position, look-at]
const VIEWS = {
  genel: [
    [1.14, 1.88, 1.3],
    [0, 0.32, 0.17],
  ],
  ust: [
    [0, 0.35, 2.0],
    [0, 0.36, 0.0],
  ],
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
  camGoal.pos
    .sub(camGoal.look)
    .multiplyScalar(Math.max(1, 1.35 / camera.aspect))
    .add(camGoal.look);
  snapCam = false;
  flying = true;
}
// per-step automatic shots: offset from a target (physics); "tool" follows the end effector
const SHOTS = [
  { at: [0, 0.37, 0.11], off: [0.3, 1.2, 0.95] },
  { at: [0.04, 0.398, 0.035], off: [0.025, 0.255, 0.435] },
  { at: [0, 0.44, 0.02], off: [0.015, 0.96, 0.96] },
  { follow: "rotor", off: [0.177, -0.138, 0.054], look: [0, -0.035, 0.003] },
  { at: [0.04, 0.41, 0.035], off: [0.09, 0.34, 0.46] },
  { at: [0, 0.43, 0.015], off: [0.01, 0.8, 1.18] },
  { follow: "tool", off: [-0.24, -0.41, 0.17], look: [-0.11, 0, -0.015] },
  { follow: "lip", ahead: 0.26, side: 0.24, up: 0.135 },
  { follow: "scoop", off: [-0.23, 0.57, 0.31] },
  { follow: "lip", ahead: 0.26, side: 0.19, up: 0.14 },
  { at: [...META.bin.pos, 0.106], off: [-0.46, 0.148, 0.097] },
  { at: [...META.shoe.pos, 0.127], off: [-0.19, 0.44, 0.18] },
];
let camMode = "steps";
const LIP = META.section.floor[0].map((v) => v / 1000); // lip in the scoop frame (x, z)
let snapCam = true;
let flying = false;
const camGoal = { pos: new THREE.Vector3(), look: new THREE.Vector3() };

function shotGoal(k) {
  if (camMode === "tool") {
    // Stay on the player side of the mast. Frame the entire rotating assembly.
    const { x, y, z } = bodies.tool.position;
    const center = new THREE.Vector3(-0.06, 0, -0.01).applyQuaternion(bodies.tool.quaternion);
    camGoal.look.copy(P(x + center.x, y + center.y, z + center.z));
    camGoal.pos.copy(camGoal.look).add(P(0.3, 0.56, 0.27));
    return;
  }
  const s = SHOTS[Math.min(k, SHOTS.length - 1)];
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
    camGoal.look.copy(P(lip.x - mouth.x * 0.043, lip.y - mouth.y * 0.043, lip.z + 0.029));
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

const studio = new THREE.Group();
world.add(studio);
studio.visible = false;
const lacquer = std(0x371621),
  brass = std(0xac6537, { metalness: 0.7 }),
  light = std(0xffb874, { emissive: 0xff8d42, emissiveIntensity: 0.75 });
function panel(x, y, z, w, d, h, m) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), m);
  mesh.position.set(x, y, z);
  studio.add(mesh);
}
panel(0, -0.73, 0.14, 9, 0.06, 6, lacquer);
panel(0, -0.12, -0.22, 2, 0.08, 0.36, std(0x201118));
for (let i = -6; i <= 6; i++) {
  const x = 0.53 * i;
  panel(x, -0.668, 0.3, 0.49, 0.06, 3, std(i % 2 ? 0x2a121d : 0x160d17));
  for (const side of [-1, 1]) {
    panel(x + side * 0.231, -0.61, 0.3, 0.014, 0.07, 3, brass);
    panel(x + side * 0.213, -0.628, 0.3, 0.003, 0.008, 3, light);
  }
  if (i % 2)
    for (const z of [-0.11, 0.45, 1.01]) {
      for (const [r, m] of [
        [0.205, brass],
        [0.18, light],
        [0.166, brass],
        [0.076, brass],
      ]) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(r, r === 0.18 ? 0.004 : 0.012, 10, 8), m);
        ring.rotation.set(Math.PI / 2, 0, Math.PI / 8);
        ring.position.set(x, -0.6, z);
        studio.add(ring);
      }
      const glow = new THREE.PointLight(0xff7536, 0.08, 0.6);
      glow.position.set(x, -0.47, z);
      if (Math.abs(i) === 1) studio.add(glow);
    }
}
function broadcast(active) {
  live = active;
  document.body.classList.toggle("live", live);
  studio.visible = live;
  if (live) {
    slowMotion = false;
    restoreArm = arm.visible;
    arm.visible = true;
    report(false);
  } else {
    arm.visible = restoreArm;
    autoCam = true;
    camMode = "steps";
    snapCam = true;
  }
  controls.enabled = !live;
  resize();
  syncButtons();
}
$("leave").onclick = $("lobby").onclick = () => broadcast(false);
$("slowmo").onclick = () => {
  slowMotion = !slowMotion;
  syncButtons();
};
$("pause").onclick = () => $("play").click();
$("replay").onclick = () => {
  seek(0);
  playing = true;
  syncButtons();
};
$("wide").onclick = () =>
  document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
function updateLive(t) {
  $("elapsed").textContent = new Date(t * 1000).toISOString().slice(14, 19);
  $("pause").textContent = playing ? "Ⅱ" : "▶";
}
function updateCamera(k, dt) {
  if (live) {
    updateLive(t);
    const target = P(0, 0.35, 0.23);
    camera.position
      .copy(P(0, 2.13, 1.18))
      .sub(target)
      .multiplyScalar(Math.max(0.93, 1.48 / camera.aspect))
      .add(target);
    controls.target.copy(target);
    camera.lookAt(target);
    camera.updateMatrixWorld();
    const dealer = P(0.04, 0.31, 0.035).project(camera);
    $("liveHouse").style.left = (1 + dealer.x) * 50 + "%";
    $("liveHouse").style.top = (1 - dealer.y) * 50 + "%";
    return;
  }
  if (autoCam) {
    shotGoal(k);
    // Compose from the recorded pose, independent of frame rate, speed and seek history.
    if (camMode === "steps" && k === 0) {
      const w = THREE.MathUtils.smoothstep(t, 0.35, 1.45);
      camGoal.look.lerp(P(0, 0.35, 0.27), 1 - w);
      camGoal.pos.lerp(P(1.05, 1.8, 1.22), 1 - w);
    }
    if (camMode === "steps" && k === 10) {
      // Pan up from the run-out to the bin without losing the low scoop.
      const tip = META.marks.gate_open;
      const w = 1 - THREE.MathUtils.smoothstep(t, tip - 0.75, tip - 0.12);
      camGoal.look.add(P(0.14 * w, -0.12 * w, -0.055 * w));
      camGoal.pos.add(P(0.06 * w, -0.25 * w, -0.005 * w));
    }
    const wide = k === 0 && camMode === "steps";
    if (wide && t >= ROUND.picks[1] - 0.08 && t < META.flips[1][1]) {
      const travel = THREE.MathUtils.smoothstep(t, ROUND.picks[1] + 0.125, ROUND.picks[1] + 0.24);
      const { x, y } = bodies.pad.position;
      camGoal.look
        .copy(P(...META.shoe.pos, META.shoe.stack_top + 0.014))
        .lerp(P(x, y, bodies.tool.position.z - 0.053), travel);
      camGoal.pos
        .copy(P(META.shoe.pos[0] + 0.155, META.shoe.pos[1] + 0.28, META.shoe.stack_top + 0.125))
        .lerp(P(x + 0.25, y + 0.125, bodies.tool.position.z + 0.018), travel);
    } else if (wide && t >= META.flips[1][1] && t < META.release[2]) {
      // Keep the vacuum pad and release point in view during the first round.
      const { x, y, z } = bodies.pad.position;
      camGoal.look.copy(P(x, y, z + 0.035));
      camGoal.pos.copy(P(x + 0.28, y + 0.45, z + 0.175));
    } else if (wide && t >= META.release[3] && t < META.release[6]) {
      camGoal.look.copy(P(-0.24, 0.39, 0.065));
      camGoal.pos.copy(P(-0.55, 1.22, 0.81));
    } else if (wide && t >= META.release[6] && t < META.release[7]) {
      camGoal.look.copy(P(0.2, 0.39, 0.06));
      camGoal.pos.copy(P(0.54, 1.22, 0.86));
    }
    const panoramic = wide || (camMode === "steps" && (k === 2 || k === 5));
    const fit = Math.max(1, (panoramic ? 1.58 : 1.02) / camera.aspect);
    camera.position.copy(camGoal.pos).sub(camGoal.look).multiplyScalar(fit).add(camGoal.look);
    controls.target.copy(camGoal.look);
    flying = false;
    snapCam = false;
    return;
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
if ((params.get("cam") ?? document.body.dataset.camera) === "player") broadcast(true);
syncButtons();

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (playing) {
    const rate = live ? (slowMotion ? 0.25 : 1) : speed;
    t += dt * rate;
    if (t >= DURATION) {
      t = DURATION;
      playing = false;
      syncButtons();
    }
  }
  scrub.value = t;
  applyTime(t);
  const k = captionAt(t);
  showRound(t, k);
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
window.__viewer = {
  seek,
  get t() {
    return t;
  },
};

// Build only the information visible at this point of the recording.
const moves = { stand: "Dur", hit: "Kart iste", double: "İkiye katla", blackjack: "Blackjack" };
let previous = "";
function showRound(t, k) {
  const show = k < 6;
  $("round").hidden = !show;
  $("inst").hidden = show;

  const count = META.release.filter((time) => time <= t).length;
  const decisions = ROUND.decisions.filter((a) => a.t <= t);
  const turned = t >= ROUND.reveal,
    settled = t >= ROUND.settle,
    betting = t < ROUND.deal_start;
  const key = [count, decisions.length, turned, settled, betting, k].join("/");
  if (key === previous) return;
  previous = key;
  if (k === 0)
    $("cap-text").textContent = betting
      ? "Yedi oyuncu birer birim yatırır. Bu turda doğal blackjack 3:2 öder."
      : CAPS[0].text;
  const seats = Array.from({ length: 8 }, () => []);
  for (let i = 0; i < count; i++)
    seats[ROUND.seats[i]].push(i === HOLE && !turned ? null : CARD_LABEL[META.cards[i]]);
  function points(cards) {
    let n = 0,
      aces = 0;
    for (const c of cards) {
      if (!c) continue;
      if (c[0] === "A") {
        aces++;
        n += 11;
      } else n += Number(c.slice(0, -1)) || 10;
    }
    while (n > 21 && aces > 0) {
      n -= 10;
      aces--;
    }
    return n || "–";
  }
  const mySeat = 2,
    base = 5;
  const money = (n) => "£" + n.toFixed(2);
  const bet =
    settled || betting
      ? 0
      : base * (decisions.some((a) => a.seat === mySeat && a.action === "double") ? 2 : 1);
  const net = settled ? ROUND.results[mySeat].net * base : 0;
  $("net").textContent = (net > 0 ? "+" : "") + money(net);
  $("wallet").textContent = money(249.11 + net - bet);
  $("stake").textContent = money(bet);
  $("liveSeats").innerHTML = ["Mila", "Alex", "Sen", "Shifty", "Lorenzo", "Ada", "Nico"]
    .map((name, i) => {
      const active = k === 2 && decisions.at(-1)?.seat === i;
      const move = decisions.filter((a) => a.seat === i).at(-1)?.action;
      const detail = settled ? ROUND.results[i].result : moves[move] || "";
      return `<div class="${active ? "acting" : ""} ${i === mySeat ? "mine" : ""}" style="left:${50 + (3 - i) * 11}%;bottom:${1.5 + Math.pow(Math.abs(i - 3), 2) * 1.6}%"><i>${points(seats[i]) === "–" ? "♙" : points(seats[i])}</i><b>${name}</b><small>${detail}</small></div>`;
    })
    .join("");
  const dealer = seats[7];
  $("liveHouse").textContent =
    dealer.length && show ? "Krupiye  ·  " + points(dealer) + (dealer.includes(null) ? " + ?" : "") : "";
  const tiles = dealer
    .map((c) =>
      c
        ? `<span class="playing-card ${RED.has(c.slice(-1)) ? "red" : ""}">${c}</span>`
        : '<span class="playing-card back" aria-label="Kapalı kart"></span>',
    )
    .join("");
  $("house").innerHTML = dealer.length
    ? `Krupiye ${tiles}<b>${points(dealer)}${dealer.includes(null) ? " + ?" : ""}</b>`
    : betting
      ? "Bahisler açık · 1 birim / oyuncu"
      : "Bahisler kapandı";
  $("players").innerHTML = seats
    .slice(0, 7)
    .map((cards, i) => {
      const current = k === 2 && decisions.at(-1)?.seat === i;
      const move = decisions.filter((a) => a.seat === i).at(-1)?.action;
      const result = ROUND.results[i];
      const net = (result.net > 0 ? "+" : "") + String(result.net).replace(".", ",");
      const label = settled ? result.result : moves[move] || (betting ? "1 birim" : "");
      const style = settled ? { Kazandı: "win", Blackjack: "win", Kaybetti: "loss" }[label] || "" : "";
      return `<div class="${current ? "acting" : ""} ${style}"><small>S${i + 1}${move === "double" ? " ×2" : ""}</small><strong>${points(cards)}</strong><span>${label}</span>${settled ? "<b>" + net + "</b>" : ""}</div>`;
    })
    .join("");
}
