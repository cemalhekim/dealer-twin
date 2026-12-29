// Tabletop card feeder of the VINGT proposal. Local frame in mm: +X runs towards the pocket.
// Magazine -140, buffer -46, turn cassette 45, open pocket 136.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

export const FEED_ANGLE = (52 * Math.PI) / 180;
export function tabletop(world, origin) {
  const mat = (color, metalness = 0.35, roughness = 0.38) =>
    new THREE.MeshStandardMaterial({ color, metalness, roughness });
  const base = mat(0x26384b),
    steel = mat(0xb7c9d4, 0.69),
    white = mat(0xe4ebe9),
    rim = mat(0x0d1523),
    rubber = mat(0xf07528, 0.06),
    paper = mat(0xfbf7ed, 0),
    teal = mat(0x029f90);
  const cell = new THREE.Group();
  cell.position.fromArray(origin);
  cell.rotation.z = FEED_ANGLE;
  cell.scale.setScalar(0.001);
  world.add(cell);
  const cover = new THREE.Group(),
    rotor = new THREE.Group();
  cell.add(cover, rotor);
  function mesh(geo, m, x, y, z, parent = cell) {
    const o = new THREE.Mesh(geo, m);
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    parent.add(o);
    return o;
  }
  const block = (x, y, z, a, b, c, m, parent) =>
    mesh(new RoundedBoxGeometry(a, b, c, 2, Math.min(1.7, c / 4, b / 4, a / 4)), m, x, y, z, parent);
  function rod(x, y, z, r, h, m, axis = "z", n = 32, parent = cell) {
    const o = mesh(new THREE.CylinderGeometry(r, r, h, n), m, x, y, z, parent);
    if (axis === "z") o.rotation.x = Math.PI / 2;
    if (axis === "x") o.rotation.z = Math.PI / 2;
    return o;
  }
  block(0, 0, 3, 389, 93, 7, base);
  block(0, 0, 7, 387, 90, 2, steel);
  for (const x of [-189, -90, 1, 93, 189])
    for (const y of [-41, 41]) {
      rod(x, y, 8, 2.4, 1.4, steel);
      rod(x, y, 8.75, 1.3, 0.25, rim, "z", 6);
    }
  // Removable magazine with a spring follower and a bottom drive roller.
  const X = -140;
  block(X, 0, 14, 100, 78, 12, base);
  block(X, 34, 105, 98, 4, 172, white);
  for (const x of [X - 46.5, X + 46.5]) {
    block(x, 0, 118, 4, 69, 151, white);
    for (const y of [-35, 35]) rod(x, y, 106, 2.4, 174, steel);
  }
  for (const y of [-32, 32]) {
    block(X, y, 24, 90, 5, 6, steel);
    block(X, y, 36, 90, 6, 3, base);
    rod(X, y, 29, 5, 7, base, "y");
  }
  const drive = new THREE.Group();
  drive.position.set(X, 0, 29);
  cell.add(drive);
  rod(0, 0, 0, 4, 78, steel, "y", 32, drive);
  for (const y of [-16, 16]) {
    rod(0, y, 0, 11, 23, rubber, "y", 32, drive);
    for (const s of [-1, 1]) block(0, y, s * 10.8, 1.6, 22, 0.7, rim, drive);
  }
  for (let i = 0; i < 104; i++) block(X, 0, 40.5 + i * 1.06, 88, 63, 1.03, i % 13 === 0 ? steel : paper);
  block(X, 0, 153, 89, 64, 5, teal);
  block(X, 0, 193, 101, 77, 6, base);
  for (const x of [X - 24, X + 24]) {
    rod(x, 0, 175, 3, 40, steel);
    const pts = Array.from(
      { length: 130 },
      (_, i) => new THREE.Vector3(x + 10 * Math.cos(i * 0.34), 10 * Math.sin(i * 0.34), 155 + (i * 35) / 129),
    );
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 260, 1.35, 8), steel, 0, 0, 0).userData.inside = true;
  }
  // Buffer, turn cassette and open pickup pocket.
  for (const x of [-46, 136]) {
    block(x, 0, 22, 90, 72, 27, base);
    block(x, 0, 37.5, 90, 69, 4.6, steel);
    for (const y of [-34, 34]) block(x, y, 41, 90, 3, 4, teal);
  }
  block(182, 0, 40, 3, 69, 5, rubber);
  for (const x of [-83, -9]) block(x, 36, 44, 7, 5, 72, steel);
  block(-0.5, 37, 44, 183, 4, 70, base);
  block(-81, 0, 51, 9, 71, 7, base);
  block(-81, -33, 45, 7, 5, 6, rubber);
  rotor.position.set(45, 0, 40.3);
  for (const y of [-33, 33]) block(0, y, 0, 89, 3, 6, rubber, rotor);
  for (const x of [-42, 42]) {
    for (const s of [-1, 1]) block(x, 0, s * 2.2, 4, 68, 2.4, steel, rotor);
    const hoop = mesh(new THREE.TorusGeometry(35, 1.6, 12, 72), steel, 45 + x, 0, 40.3);
    hoop.rotation.y = Math.PI / 2;
    for (const y of [-26, 26]) {
      rod(45 + x, y, 10, 4, 6, rim, "x");
      block(45 + x, y, 10, 9, 12, 5, base);
    }
  }
  // Opaque covers. They come off in the section view.
  const lid = mat(0x141d2b, 0.35, 0.42);
  block(1, 0, 87, 186, 92, 2, lid, cover);
  for (const y of [-45, 45]) block(1, y, 47, 186, 2, 82, lid, cover);
  block(93, 0, 67, 2, 92, 42, lid, cover);
  block(1, 0, 88.4, 150, 5, 0.6, teal, cover);
  for (const y of [-41, 41]) block(X, y, 105, 102, 4, 176, lid, cover);
  block(X - 50, 0, 105, 4, 84, 176, lid, cover);
  block(X + 50, 0, 140, 4, 84, 106, lid, cover);
  block(X, 0, 197, 104, 86, 2, lid, cover);
  // Closed covers hide everything but the base plate and the pocket.
  const inside = cell.children.filter((o) => o !== cover && (o.userData.inside || (o.isObject3D && !o.element && o.position.x < 90 && o.position.z > 9)));
  return {
    cell,
    open(active) {
      cover.visible = !active;
      for (const o of inside) o.visible = active;
    },
    // The roller turns only while it draws a card into the buffer.
    update(t, shown, cassette) {
      rotor.rotation.x = cassette || 0;
      let travel = 0;
      for (const s of shown) if (s > 0) travel += 94 * THREE.MathUtils.smoothstep(t, s, s + 0.15);
      drive.rotation.y = -travel / 11;
    },
  };
}
