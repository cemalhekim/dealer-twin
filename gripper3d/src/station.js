import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { canvasTex } from "./table.js";
export function station(world, origin, integrated = false) {
  const group = (root) => {
    let g = new T.Group();
    root.add(g);
    return g;
  };
  const cell = group(world);
  cell.position.fromArray(origin);
  cell.scale.setScalar(0.001);
  const mat = (color, metalness = 0.3, roughness = 0.4) => new T.MeshStandardMaterial({ color, metalness, roughness });
  const dark = mat(0x1e2b37),
    metal = mat(0xbfcbd4, 0.74, 0.3),
    gun = mat(0x536471, 0.7),
    rubber = mat(0x141b22, 0.02),
    mint = mat(0x2ad6bf),
    gold = mat(0xf5a445, 0.45),
    ivory = mat(0xf7f1e4, 0.04);
  function put(g, geo, m, x, y, z) {
    const a = new T.Mesh(geo, m);
    a.position.set(x, y, z);
    a.castShadow = a.receiveShadow = true;
    g.add(a);
    return a;
  }
  function box(g, m, x, y, z, w, d, h, b = 0.5) {
    return put(g, new RoundedBoxGeometry(w, d, h, 2, b), m, x, y, z);
  }
  function cyl(g, m, x, y, z, rad, h, n = 36) {
    let a = put(g, new T.CylinderGeometry(rad, rad, h, n), m, x, y, z);
    a.rotation.x = Math.PI / 2;
    return a;
  }
  function label(g, text, x, y, z, w, h, reverse = false) {
    const tex = canvasTex(1024, 128, (c) => {
      c.fillStyle = "#cfe4ee";
      c.textAlign = "center";
      c.font = "600 86px Helvetica";
      c.fillText(text, 512, 96);
    });
    const a = put(
      g,
      new T.PlaneGeometry(w, h),
      new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }),
      x,
      y,
      z,
    );
    a.rotation.order = "ZXY";
    a.rotation.x = Math.PI / 2;
    if (reverse) a.rotation.z = Math.PI;
    a.castShadow = false;
  }
  box(cell, dark, -35, 0, -156, 324, 103, 12, 3);
  box(cell, metal, -35, 0, -147, 315, 95, 6, 1);
  for (const x of [-183, 112])
    for (const y of [-42, 42]) {
      cyl(cell, gun, x, y, -143, 3.8, 2);
      cyl(cell, rubber, x, y, -141.9, 1.9, 0.4, 6);
    }
  for (const x of [-187, -89, 85])
    for (const y of [-29, 29]) {
      box(cell, gun, x, y, -75, 9, 10, 140, 1);
      box(cell, metal, x, y, -137, 14, 15, 14, 1);
    }
  box(cell, dark, 1, 0, -78, 171, 56, 131, 5);
  for (let i = 0; i < 9; i++) box(cell, rubber, 46 + i * 3.4, -28, -90, 1.6, 2, 43);
  box(cell, mint, -53, -28, -90, 24, 1.8, 2);
  label(cell, "ASTRA   /   02", -18, -28.3, -60, 115, 15);
  box(cell, gun, -138, 0, -82, 91, 64, 5);
  box(cell, ivory, -138, 0, -38.5, 88, 63, 82, 2);
  for (let i = 0; i < 65; i++) box(cell, metal, -138, -31.55, -77 + 1.18 * i, 84, 0.1, 0.18, 0);
  const pts = [];
  for (let i = 0; i <= 480; i++) {
    const a = (i / 480) * Math.PI * 14;
    pts.push(new T.Vector3(-138 + 19 * Math.sin(a), 19 * Math.cos(a), -144 + (i / 480) * 60));
  }
  put(cell, new T.TubeGeometry(new T.CatmullRomCurve3(pts), 400, 1.5, 8), metal, 0, 0, 0);
  box(cell, gun, -35, 0, -8, 312, 71, 8, 1);
  box(cell, metal, -46, 0, 0.0, 92, 65, 6, 0.22);
  box(cell, ivory, -138, 0, 2.7, 88, 63, 0.6, 0.1);
  box(cell, metal, -1.0, 0, 0, 2, 65, 6, 0.1);
  box(cell, dark, 45, 0, -2, 90, 65, 4, 0.2);
  box(cell, metal, 91, 0, 0, 2, 65, 6, 0.15);
  const shield = group(cell),
    rear = group(cell);
  box(shield, dark, -35, 33.5, 45.5, 312, 2, 99, 0.6);
  box(shield, gun, -35, 33.5, 94, 312, 2, 2);
  box(shield, mint, -35, 34.65, 84, 262, 0.6, 1);
  label(shield, "A S T R A", -35, 34.7, 52, 145, 19, true);
  box(rear, gun, -35, -33.5, 36, 312, 2, 80, 0.7);
  for (let x = -180; x <= 110; x += 5) box(shield, metal, x, 32.4, 12, 0.35, 0.2, x % 20 ? 3 : 6, 0);
  for (const x of [-182, 111])
    for (const z of [13, 77]) {
      const a = cyl(shield, metal, x, 33.3, z, 2.7, 1.6, 6);
      a.rotation.x = 0;
    }
  const slider = group(cell);
  box(slider, gold, 0, 0, 0, 2, 53, 2, 0.15);
  for (let y of [-1, 1]) {
    box(cell, gun, -45, y * 38, 4, 293, 7, 10);
    box(cell, metal, -45, y * 40, 6, 287, 4, 3);
    box(slider, gold, 0, y * 29, 0, 2, 7, 2, 0.12);
    box(slider, dark, 0, y * 38, 1, 12, 9, 12, 1);
  }

  if (integrated) {
    // Saddle clamps connect the cartridge to the dealer-side apron.
    for (const x of [-154, 65]) {
      box(cell, gun, x, 59, -91, 24, 55, 12, 2);
      box(cell, metal, x, 81, -69, 24, 10, 54, 1);
      box(cell, gun, x, 90, -40, 24, 28, 5, 1);
      cyl(cell, gold, x, 92, -36, 4, 4, 6);
    }
  }
  return { cell, shield, rear, slider, put, cyl, metal, rubber, gold, gun, mint, dark };
}
