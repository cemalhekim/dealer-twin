import {station} from "./station.js";
import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import {
  cardFace,
  cardEdge,
  backMat,
  cardBlank,
  buildTable,
  canvasTex,
} from "./table.js";
import { scara } from "./hardware.js";
const data = window.SLIDER,
  { frames, origin, result: r, tests } = data,
  $ = (id) => document.getElementById(id);
const renderer = new T.WebGLRenderer({
  canvas: document.querySelector("canvas"),
  antialias: true,
});
renderer.setPixelRatio(Math.min(2, devicePixelRatio));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(36, 1, 0.002, 10),
  orbit = new OrbitControls(camera, renderer.domElement);
scene.background = new T.Color(0x19232d);
scene.environment = new T.PMREMGenerator(renderer).fromScene(
  new RoomEnvironment(),
  0.04,
).texture;
scene.environmentIntensity = 0.78;
const group = (root) => {
  let g = new T.Group();
  root.add(g);
  return g;
};
const world = group(scene);
world.rotation.x = -Math.PI / 2;
const pos = (x, y, z) => new T.Vector3(x, z, -y);
const {cell,rear,shield,slider,put,cyl,metal,rubber,gold,gun,mint,dark}=station(world,origin);
const sun = new T.DirectionalLight(0xfff1d8, 1.8);
sun.position.set(-0.35, 1.6, 0.68);
sun.target.position.copy(pos(...origin));
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.00015;
sun.shadow.normalBias = 0.00035;
Object.assign(sun.shadow.camera, {
  left: -0.46,
  right: 0.46,
  top: 0.46,
  bottom: -0.46,
  near: 0.1,
  far: 3,
});
scene.add(sun, sun.target, new T.HemisphereLight(0xe4f0ff, 0x646976, 0.7));
world.add(buildTable({ slider: true, shoe: { pos: origin.slice(0, 2) } }));
const arm = scara(world);
const pad = group(cell);
for (const [m, z, rad, h] of [
  [rubber, -1, 12.5, 2],
  [rubber, 1, 10, 2],
  [metal, 4, 8, 4],
  [gold, 9, 6.6, 6],
  [metal, 40, 5, 57],
  [gun, 73, 11, 10],
  [mint, 78, 11, 0.9],
  [dark, 90, 19, 23],
  [metal, 105, 24, 7],
  [gun, 117, 15, 17],
])
  cyl(pad, m, 0, 0, z, rad, h);
for (let i = 0; i < 6; i++)
  cyl(
    pad,
    rubber,
    20 * Math.cos((i * Math.PI) / 3),
    20 * Math.sin((i * Math.PI) / 3),
    109,
    1.8,
    2,
    6,
  );
const cards = data.labels.map((name) => {
  const g = group(cell);
  const face = new T.MeshBasicMaterial({ map: cardFace(name) });
  const c = put(
    g,
    cardBlank(0.0315, 0.044, 0.00015),
    [face, backMat, cardEdge],
    0,
    0,
    0,
  );
  c.scale.setScalar(1000);
  c.rotation.z = Math.PI / 2;
  return g;
});
// The previous 14 placements are context from the same seven-seat deal plan.
for (const [name, x, y, yaw, layer] of data.context) {
  const c = put(
    world,
    cardBlank(0.0315, 0.044, 0.00015),
    [new T.MeshBasicMaterial({ map: cardFace(name) }), backMat, cardEdge],
    x,
    y,
    0.00022 + layer * 0.00036,
  );
  c.rotation.z = yaw;
}
const modes = ["cut", "side", "above", "player"];
let view = "cut",
  playing = true,
  time = 0;
function choose(v) {
  view = v;
  for (const id of modes) $(id).classList.toggle("active", v === id);
  const live = v === "player",
    fit = live
      ? Math.max(0.93, 1.48 / camera.aspect)
      : Math.max(1, 1.53 / camera.aspect);
  const target = live
    ? pos(0, 0.35, 0.23)
    : pos(...origin).add(pos(0.001, 0, 0.03));
  const delta = {
    cut: pos(0.162, -0.515, 0.274),
    above: pos(0, -0.001, 0.625),
    side: pos(0, -0.57, 0.013),
    player: pos(0, 1.78, 0.95),
  }[v];
  orbit.enabled = !live;
  orbit.target.copy(target);
  camera.position.copy(target).addScaledVector(delta, fit);
  camera.fov = live ? 38 : 36;
  camera.updateProjectionMatrix();
  orbit.update();
  rear.visible = live || v === "above";
  shield.visible = true;
}
for (const v of modes) $(v).onclick = () => choose(v);
onresize = () => {
  camera.aspect = innerWidth / innerHeight;
  renderer.setSize(innerWidth, innerHeight);
  choose(view);
};
onresize();
const phases = [
  [
    0,
    240,
    "01  Hücre",
    "15. kart hücreye düşüyor",
    "Tam besleme  ·  90 × 65 mm yatak  ·  3 mm derinlik",
  ],
  [
    420,
    1080,
    "02  Yarım besleme",
    "16. kart yarıda duruyor",
    "Kartın ön kenarı hücrenin 44 mm içinde durur.",
  ],
  [
    1105,
    1320,
    "03  Kaldır",
    "15. kart 16'yı çeviriyor",
    "İlk 95 mm kaldırmada 26 mm ilerler. Ardından 40 mm dikey yükselir.",
  ],
  [
    1375,
    1510,
    "04  Dönüş",
    "16. kart sırtı yukarı düşüyor",
    "Sürgü geri çekilir. 16. karta motor bağlı değil.",
  ],
  [
    1595,
    1840,
    "05  İkinci itiş",
    "Kapalı kart hücreye giriyor",
    "İlk kart hücreyi geçti. Sürgü ikinci kez ilerler.",
  ],
  [
    1880,
    2000,
    "06  Sonuç",
    "16. kart kapalı ve hazır",
    "Merkezden sapma " + r.error.toFixed(2) + " mm  ·  Nominal simülasyon",
  ],
];
function toggle(on) {
  playing = on;
  $("play").textContent = on ? "Duraklat" : "Oynat";
}
$("play").onclick = () => toggle(!playing);
$("time").oninput = (e) => {
  time = +e.target.value;
  toggle(false);
};
for (const [, jump, name] of phases) {
  let b = document.createElement("button");
  b.textContent = name;
  b.onclick = () => {
    time = jump;
    toggle(false);
  };
  $("steps").append(b);
}
$("report").onclick = () => {
  toggle(false);
  $("results").showModal();
};
$("stats").innerHTML =
  "<p><strong>" +
  tests.filter((a) => a.ok).length +
  " / " +
  tests.length +
  " koşul</strong> tüm iç kontrolleri geçti. Kartlar arası sürtünme 0,25–0,35, besleme 44 ± 0,25 mm, zaman adımı 0,05 ve 0,10 ms.</p><p>Kriterler: yarım besleme, ikinci itişten önce dönüş, kapalı ve düz yerleşim, merkez hatası ≤ 1 mm, temas gömülmesi ≤ 0,15 mm.</p><p>" +
  tests.filter((x) => x.blocked).length +
  " koşulda kart köşelerinden dört oyuncu kamera konumuna çizilen ışınlar sipere çarptı. Yalnızca modellenen kamera test edildi.</p><p>Ayrı ara değer taraması: " +
  data.extra.filter((a) => a.ok).length +
  "/" +
  data.extra.length +
  " geçti. İkinci itişte sürgü yüksekliği kartın arka kenarına göre ayarlanır. Sensör geri bildirimi ideal kabul edildi. İki rijit kart ve ideal vakum bağlantısı. Başlangıçta iki kart hazır. Hazne yayı, tekilleştirme ve robot dinamiği test dışında. 2,1 saniyelik deney tam dağıtım süresi değildir.</p>";
let last = performance.now();
function render(now) {
  if (playing)
    time = (time + Math.min(100, now - last) * Number($("speed").value)) % 2100;
  last = now;
  const f = frames[Math.min(frames.length - 1, Math.floor(time / 5))];
  cards.forEach((card, i) => {
    const j = i * 7;
    card.position.fromArray(f, j);
    card.quaternion.set(f[j + 4], f[j + 5], f[j + 6], f[j + 3]).normalize();
  });
  slider.position.fromArray(f, 14);
  pad.position.fromArray(f, 17);
  arm.update(
    cell.position
      .clone()
      .addScaledVector(pad.position, 0.001)
      .add(new T.Vector3(0, 0, 0.094)),
  );
  const idx = phases.findLastIndex((p) => time >= p[0]);
  const live = view === "player";
  $("tag").textContent = live
    ? "OYUNCU KAMERASI"
    : "DENEY   /   " + String(idx + 1).padStart(2) + " — 06";
  $("title").textContent = live ? "Opak görüş siperi" : phases[idx][3];
  $("desc").textContent = live
    ? "Masa kamerası sabit  ·  Hazne ve hücre perdenin arkasında"
    : phases[idx][4];
  [...$("steps").children].forEach((el, i) =>
    el.classList.toggle("active", i === idx),
  );
  $("time").value = time;
  $("clock").textContent = (time / 1000).toFixed(3) + " s";
  renderer.render(scene, camera);
  requestAnimationFrame(render);
}
requestAnimationFrame(render);
