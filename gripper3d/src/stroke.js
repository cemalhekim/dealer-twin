// Display-only changes to the exposed sleeve and the service loop.
// Inputs are the measured offsets from the assembly pose, in mm.
export function stroke(mesh, p, unit=1) {
  const sleeve=p.name==="Bobin kovanı";
  if(!sleeve && p.name!=="Vakum döngüsü")return null;
  const pos=mesh.geometry.attributes.position;
  const weights=p.v.filter((_,i)=>i%3===0).map((x,i)=>{
    const y=p.v[3*i+1];
    if(sleeve)return Math.max(0,Math.min(1,(128.002-y)/15.652));
    const a=Math.max(0,Math.min(1,(Math.hypot(x,y)-3)/49));
    return 1-a*a*(3-2*a);
  });
  mesh.frustumCulled=false;
  return (feed,pad)=>{
    const dim=sleeve?1:2;
    for(let i=0;i<weights.length;i++){
      const n=i*3+dim;
      pos.array[n]=unit*(p.v[n]+weights[i]*(sleeve?feed:pad));
    }
    pos.needsUpdate=true;
    if(!sleeve)mesh.geometry.computeVertexNormals();
  };
}
