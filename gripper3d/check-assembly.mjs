// Run after generating data/scenario.json. Validate the actual render transforms
// without asking WebGL to draw the entire 100 Hz recording.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { Group, Vector3 } from "three";
import { assembly, scara } from "./src/hardware.js";

const { frames, meta } = JSON.parse(readFileSync(new URL("./data/scenario.json", import.meta.url)));
assert(frames.length > 0);
const b = { world: new Group() };
for (const key of meta.tracked) {
  b[key] = new Group();
  b.world.add(b[key]);
}
const arm = scara(b.world);
const update = assembly(b, meta.section);
const obj = (name) => b.world.getObjectByName(name);
const pt = (g, x = 0, y = 0, z = 0) => new Vector3(x, y, z).applyMatrix4(g.matrixWorld);
const maxima = {};
function aligned(name, a, c, t) {
  const gap = a.distanceTo(c) * 1000;
  maxima[name] = Math.max(maxima[name] || 0, gap);
  assert(gap < 0.05, `${name} gap ${gap} mm at ${t}s`);
}
for (const { b: poses, t } of frames) {
  poses.forEach(([x, y, z, w, i, j, k], n) => {
    const g = b[meta.tracked[n]];
    g.position.set(x, y, z);
    g.quaternion.set(i, j, k, w).normalize();
  });
  arm.update(b.tool.position);
  update();
  b.world.updateMatrixWorld(true);
  aligned("elbow", pt(obj("upperArm"), 0.425, 0, 0.095), pt(obj("forearm")), t);
  aligned("wrist", pt(obj("forearm"), 0.425), pt(obj("quill"), 0, 0, 0.46 - b.tool.position.z), t);
  assert(b.tool.position.z + 0.528 > 0.575 && b.tool.position.z + 0.031 < 0.401, `quill stroke at ${t}`);
  aligned("flange", pt(obj("quill"), 0, 0, 0.031), pt(b.tool, 0, 0, 0.031), t);
  aligned("pad", pt(obj("padRam"), 0, 0, -0.0005), pt(b.pad), t);
  aligned("hinge", pt(b.tool, -0.145, 0, -0.045), pt(b.scoop), t);
  aligned("servo", pt(b.feed), pt(b.rotor), t);
  for (const n of ["roller", "guide", "feeder"]) {
    for (const y of [-0.05, 0.05]) aligned(n, pt(obj(n + "Bearing"), 0, y), pt(b[n], 0, y), t);
  }
}
console.log(frames.length, "poses checked. Maximum axis offsets (mm)", maxima);
