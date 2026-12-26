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
  if (integrated) {
    // All coordinates relative to the centre of the lift at felt level, mm.
    const slider = group(cell), cage = group(cell), rim = group(cell);
    const rollers = [];
    const panel = new T.MeshStandardMaterial({color:0x552032,roughness:.92});
    const glass = new T.MeshStandardMaterial({color:0xa8dbea,transparent:true,opacity:.18,depthWrite:false});
    box(cell, dark, -100, 0, -250, 316, 104, 8, 3);
    box(cell, gun, -100, 0, -243, 306, 97, 6);
    box(cell, gun, -100, -46, -135, 305, 6, 210);
    for(const x of [-249,-150,-50,49]){
      for(const y of [-40,40]){
        box(cell,metal,x,y,-136,5,7,212);
        cyl(cell,gun,x,y,-237,5,5);
      }
    }
    // Constant-height magazine with a spring follower.
    const stack=group(cell);
    box(stack, ivory, -200,0,-144.4,88,63,124.8,2);
    for(let i=0;i<60;i++)box(stack,metal,-200,31.55,-204+i*2,86,.12,.17,0);
    box(cell,glass,-200,34,-145,92,3,134);
    box(stack,metal,-200,0,-210,90,66,5);
    const pts = Array.from({length:241},(_,j)=>new T.Vector3(-200+18*Math.cos(j*Math.PI/24),18*Math.sin(j*Math.PI/24),-238+j*26/240));
    const spring=put(cell,new T.TubeGeometry(new T.CatmullRomCurve3(pts),240,1.3,8,false),metal,0,0,0);
    // Opposed rollers inside a cage journalled about Y.
    cage.position.set(-100,0,-81.85);
    for(const s of [-1,1]){
      box(cage,s>0?glass:gun,0,s*34,0,83,4,22,3);
      box(cage,gold,0,s*36.2,0,71,.5,2,.2);
      const shaft=cyl(cage,metal,0,s*39,0,6,9);
      shaft.rotation.x=Math.PI/2;
      const hub=cyl(cell,gun,-100,s*45,-81.85,11,7);
      hub.rotation.x=Math.PI/2;
      box(cell,s>0?glass:gun,-100,s*43,-57,22,5,54);
    }
    const drive=cyl(cell,dark,-100,-64,-81.85,16,34);
    drive.rotation.x=Math.PI/2;
    function roll(g,x,z,s){
      const axle=group(g);
      axle.position.set(x,0,z);
      cyl(axle,metal,0,0,0,2.1,68).rotation.x=Math.PI/2;
      for(const y of [-21,21]){
        cyl(axle,rubber,0,y,0,5,15).rotation.x=Math.PI/2;
        box(axle,gold,0,y,4.95,1.4,14,.1,0);
      }
      rollers.push([axle,s]);
    }
    for(const x of [-32,0,32]) for(const s of [-1,1]) roll(cage,x,s*5.15,s);
    for(const x of [-227,-171]){
      roll(cell,x,-76.7,1);
      for(const s of [-1,1]) box(cell,gun,x,s*34,-53,7,4,47);
    }
    // Vacuum platen keeps the card attached during the upward deceleration.
    box(slider,gun,0,0,-4,90,65,7,2);
    box(slider,panel,0,0,-.55,89.8,64.8,1,1);
    for(const x of [-28,-14,0,14,28])for(const y of [-18,0,18])
      cyl(slider,dark,x,y,-.04,1.15,.06);
    cyl(slider,metal,0,0,-64,7,114);
    cyl(cell,gun,0,0,-174,16,128);
    cyl(cell,gold,0,0,-112,17,5);
    for(const x of [-32,32]){
      cyl(cell,metal,x,0,-174,4,130);
      cyl(slider,gun,x,0,-64,6,114);
    }
    for(const s of [-1,1]){
      box(rim,gun,0,s*34,-1.7,96,3,3.4);
      box(rim,gun,s*46.5,0,-1.7,3,66,3.4);
      box(rim,gold,0,s*34,.05,87,.6,.1,0);
      for(const x of [-46.5,46.5]) cyl(rim,metal,x,s*34,.02,.85,.1,6);
    }
    box(cell,dark,-100,41,-154,96,6,30,3);
    label(cell,"ASTRA   /   03",-100,44.1,-154,83,11,true);
    box(cell,mint,-100,44.2,-165,62,.6,1);
    return { cell, slider, rim, update(t, mark, hole, cards) {
      const job = mark.feed[hole];
      const u = T.MathUtils.smoothstep(t*100,job.center,job.center+mark.turn_ticks);
      const rise=mark.feed.reduce((sum,v)=>sum+.3*T.MathUtils.smoothstep(t*100,v.start+10,v.start+14),0);
      stack.scale.z=1-rise/124.8;
      stack.position.z=-82*(1-stack.scale.z);
      spring.scale.z=1+rise/26;
      spring.position.z=238*(spring.scale.z-1);
      const reset = T.MathUtils.smoothstep(t*100,job.lift+1,job.lift+21);
      cage.rotation.y=Math.PI*(u-reset);
      let travel=0;
      mark.feed.forEach((v,i)=>{
        if(t*100>=v.lift) travel+=200;
        else if(t*100>v.start) travel+=200+(cards['c'+String(i+1).padStart(2,'0')].position.x-origin[0])*1000;
      });
      for(const [g,s] of rollers){
        // The inverted nip needs the opposite spin to deliver towards +X.
        const exit = g.parent===cage ? T.MathUtils.clamp(travel-(hole*200+100),0,100) : 0;
        g.rotation.y=-s*(travel-2*exit)/5;
      }
    }};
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

  return { cell, shield, rear, slider, put, cyl, metal, rubber, gold, gun, mint, dark };
}
