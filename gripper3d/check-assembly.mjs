// Run after generating data/scenario.json. Validate the actual render transforms
// without asking WebGL to draw the entire 100 Hz recording.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { Box3, Group, Vector3 } from "three";
import { assembly, scara, ARM } from "./src/hardware.js";

const file = process.argv.includes("--lift") ? "integrated-lift.json" : "integrated.json";
const { frames, meta } = JSON.parse(readFileSync(new URL("../out/cad/" + file, import.meta.url)));
assert(frames.length > 0);
const b = { world: new Group() };
for (const key of meta.tracked) {
  b[key] = new Group();
  b.world.add(b[key]);
}
const arm = scara(b.world);
const update = assembly(b, meta.section, meta.slider);
const obj = (name) => b.world.getObjectByName(name);
const pt = (g, x = 0, y = 0, z = 0) => new Vector3(x, y, z).applyMatrix4(g.matrixWorld);
const maxima = {};
const scoopBox = new Box3();
const bin = new Box3(new Vector3(.385,-.045,0), new Vector3(.515,.115,.08));
const partBox = new Box3();
const overlaps = new Set();
let minScoopZ = Infinity, binGap = Infinity;
// TS2-80: J1 ±180°, J2 ±155°, J4 ±500° about a flange zero set at commissioning.
const limits = [180, 155, ARM.stroke * 1000, 500];
const peaks = [0, 0, 0, 0];
// Feeder hood behind the pocket, world frame (feed direction +Y).
const hood = meta.layout === "slide" && new Box3(
  new Vector3(meta.origin[0] - .038, meta.origin[1] - .232, 0),
  new Vector3(meta.origin[0] + .038, meta.origin[1] - .0445, .038));
let hoodGap = Infinity, scoopGap = Infinity;
let wrist = 0,
  reach = 0;
const wrap = (x) => Math.atan2(Math.sin(x), Math.cos(x));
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
  if (meta.slider && t <= meta.release.at(-1)) {
    scoopBox.setFromObject(b.scoop).expandByObject(b.trapdoor);
    minScoopZ = Math.min(minScoopZ, scoopBox.min.z);
    assert(scoopBox.min.z > 0, `Scoop below felt at ${t}s`);
    if(meta.central) for(const key of ["tool","scoop","roller","feeder","guide","trapdoor"]){
      b[key].traverse(g=>{
        if(!g.isMesh) return;
        partBox.setFromObject(g,true);
        if(bin.intersectsBox(partBox)) overlaps.add(t);
        if (key === "scoop" || key === "trapdoor") {
          const dx = Math.max(0, bin.min.x - partBox.max.x, partBox.min.x - bin.max.x);
          const dy = Math.max(0, bin.min.y - partBox.max.y, partBox.min.y - bin.max.y);
          binGap = Math.min(binGap, Math.hypot(dx, dy));
        }
      });
    }
  }
  if (hood) for (const key of ["tool", "pad", "scoop", "roller", "feeder", "guide", "trapdoor"]) {
    // Everything on the wrist stays above the fixed hood at all times.
    b[key].traverse(g => {
      if (!g.isMesh) return;
      partBox.setFromObject(g, true);
      const dx = Math.max(0, hood.min.x - partBox.max.x, partBox.min.x - hood.max.x);
      const dy = Math.max(0, hood.min.y - partBox.max.y, partBox.min.y - hood.max.y);
      const dz = Math.max(0, partBox.min.z - hood.max.z, hood.min.z - partBox.max.z);
      hoodGap = Math.min(hoodGap, Math.hypot(dx, dy, dz));
      if (key === "scoop" || key === "trapdoor") scoopGap = Math.min(scoopGap, Math.hypot(dx, dy));
      if (dx || dy) return;
      assert(partBox.min.z > hood.max.z, `${key} hits the feeder hood at ${t}s`);
    });
  }
  aligned("elbow", pt(obj("upperArm"), ARM.first, 0, 0.1045), pt(obj("forearm")), t);
  aligned("wrist", pt(obj("forearm"), ARM.second), pt(obj("quill"), 0, 0, 0.516 - b.tool.position.z), t);
  const shoulder = obj("upperArm").rotation.z,
    forearm = obj("forearm").rotation.z;
  const yaw = 2 * Math.atan2(b.tool.quaternion.z, b.tool.quaternion.w);
  // Tool is clocked 225 degrees on the shaft. Unwrap the wrist through the sweep.
  wrist += wrap(yaw - forearm + 1.25 * Math.PI - wrist);
  const j3 = ARM.zHome - b.tool.position.z - 0.031;
  assert(j3 >= 0);
  const deg = 180 / Math.PI;
  const axes = [wrap(shoulder - Math.PI / 2) * deg, wrap(forearm - shoulder) * deg, j3 * 1000, wrist * deg];
  axes.forEach((v, i) => {
    peaks[i] = Math.max(peaks[i], Math.abs(v));
    assert(Math.abs(v) <= limits[i], `J${i + 1} out of range at ${t}s: ${v}`);
  });
  reach = Math.max(reach, Math.hypot(b.tool.position.x, b.tool.position.y - ARM.baseY));
  aligned("flange", pt(obj("quill"), 0, 0, 0.031), pt(b.tool, 0, 0, 0.031), t);
  aligned("pad", pt(obj("padRam"), 0, 0, -0.0005), pt(b.pad), t);
  aligned(
    "hinge",
    pt(b.tool, meta.section.hinge_in_tool[0] / 1000, 0, meta.section.hinge_in_tool[1] / 1000),
    pt(b.scoop),
    t,
  );
  for (const y of [-0.068, 0.068]) {
    const pivot = [-0.082, y, -0.019];
    aligned("gate", pt(b.scoop, ...pivot), pt(b.trapdoor, ...pivot), t);
  }
  if(!meta.slider) aligned("servo", pt(b.feed), pt(b.rotor), t);
  for (const n of ["roller", "guide", "feeder"]) {
    for (const y of [-0.05, 0.05]) aligned(n, pt(obj(n + "Bearing"), 0, y), pt(b[n], 0, y), t);
  }
}
console.log(frames.length, "poses checked. Maximum axis offsets (mm)", maxima);
console.log(meta.robot + " maximum reach (mm)", reach * 1000, "axis peaks (deg,deg,mm,deg)", peaks);

if (meta.slider) console.log("Minimum scoop height during deal (mm)", minScoopZ * 1000);

if (hood) {
  assert(Number.isFinite(hoodGap) && Number.isFinite(scoopGap) && hoodGap > 0);
  console.log("Minimum tool / hood AABB separation (mm)", hoodGap * 1000);
  console.log("Minimum scoop / hood XY separation (mm)", scoopGap * 1000);
}
if (Number.isFinite(binGap)) console.log("Minimum scoop / bin XY separation during deal (mm)", binGap * 1000);
assert(!overlaps.size, `Bin interference at ${[...overlaps][0]}s`);
