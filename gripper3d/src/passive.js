// The CAD pose has the fingers fully inserted and the cup at 36 mm.
// Body origins are expressed in that same fixture pose, in mm.
import * as T from "three";
import {stroke} from "./stroke.js";
import { assembly } from "./hardware.js";

export function passiveAssembly(b, section, parts) {
  // Retain the shoe and bin fittings. Their coordinates are unchanged.
  const sceneParts = { ...b };
  for (const n of ["tool", "pad", "feed", "rotor", "scoop", "trapdoor", "presser"])
    sceneParts[n] = new T.Group();
  const shoe = assembly(sceneParts, section);
  const origins = {
    tool: [0, 0, 0], pad: [0, 0, -57], feed: [0, 54, -61.15], rotor: [0, 54, -61.15],
    finger_up: [0, 54, -61], finger_down: [0, 54, -61.30],
    scoop: [-100, 0, -45], trapdoor: [-100, 0, -45],
  };
  const deform = [];
  for (const p of parts) {
    // Keep the simulated contact surfaces of the scoop, gate and rollers.
    if (p.id === "REF" || p.id === "S4" || p.id === "S5") continue;
    if (p.id === "S3" && !/Mesnet|braketi|taşıyıcı|Köprü|Kapak kolu/.test(p.name)) continue;
    let parent = ({ base: "tool", vac: "tool", pad: "pad", slide: "feed", spin: "rotor", scoop: "scoop", gate: "trapdoor" })[p.group];
    if (p.id === "S1" || p.id === "S2") parent = "tool";
    if (p.group === "scoop" && p.id === "B1" && Math.abs(p.v[1]) > 78) parent = "tool";
    if (p.id === "J1" || p.name.includes("pabuç")) parent = p.name.startsWith("Üst") ? "finger_up" : "finger_down";
    const g = new T.BufferGeometry();
    g.setAttribute("position",new T.Float32BufferAttribute(p.v,3));
    g.setIndex(p.i);
    g.computeVertexNormals();
    const [x,y,z] = origins[parent];
    g.translate(-x,-y,-z);
    g.scale(.001,.001,.001);
    const mat = new T.MeshStandardMaterial({color:p.color,metalness:["J1","V1","V3"].includes(p.id)?.06:.65,roughness:.36,side:T.DoubleSide});
    const mesh = new T.Mesh(g,mat);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.name=p.name;
    b[parent].add(mesh);
    const adjust=stroke(mesh,p,.001);
    if(adjust)deform.push(()=>adjust(
      Math.sqrt(Math.max(0,b.tool.position.distanceToSquared(b.feed.position)*1e6-61.15**2))-54,
      57-1000*b.pad.position.distanceTo(b.tool.position)
    ));
    if(p.id==="J3" && p.group==="spin") {
      const up=p.name.startsWith("Üst");
      deform.push(() => {
        const d=(up?b.finger_up:b.finger_down).position.distanceTo(b.rotor.position);
        mesh.scale.z=1+(.00015-d)/.00464;
        mesh.position.z=(up?1:-1)*.005995*(1-mesh.scale.z);
      });
    }
  }
  return () => {shoe();for(const update of deform)update()};
}
