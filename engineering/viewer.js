import * as T from 'three';
import {stroke} from './src/stroke.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
const $=s=>document.getElementById(s), root=$('model');
const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
root.appendChild(renderer.domElement);
renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,5000);
camera.up.set(0,0,1);
const controls=new OrbitControls(camera,renderer.domElement);
controls.enablePan=true;controls.zoomToCursor=true;
const pm=new T.PMREMGenerator(renderer);
scene.environment=pm.fromScene(new RoomEnvironment(),.025).texture;
scene.environmentIntensity=.86;
renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.toneMappingExposure=.81;
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=T.PCFSoftShadowMap;
scene.add(new T.HemisphereLight(0xfffaff,0x8294aa,.54));
for(const [x,y,z,v] of [[250,-240,550,2.1],[-300,190,100,1.35],[230,200,-200,.58]]){
 const key=new T.DirectionalLight(z<0?0xc1dbff:0xfff7f1,v);key.position.set(x,y,z);scene.add(key);
 if(z>500){key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-265,right:265,top:265,bottom:-265,near:1,far:1100});key.shadow.normalBias=.09;key.shadow.bias=-.00015}
}
function artwork(back){
 const c=document.createElement('canvas');c.width=630;c.height=880;
 const ctx=c.getContext('2d');ctx.fillStyle='#fffbf1';ctx.fillRect(0,0,630,880);
 if(back){
  ctx.fillStyle='#912338';ctx.fillRect(23,23,584,834);
  ctx.strokeStyle='#edc898';ctx.lineWidth=2;
  for(let i=-840;i<1450;i+=24){ctx.beginPath();ctx.moveTo(i,23);ctx.lineTo(i+834,857);ctx.moveTo(i,23);ctx.lineTo(i-834,857);ctx.stroke()}
  ctx.strokeStyle='#fffaf0';ctx.lineWidth=36;ctx.strokeRect(4,4,622,872);
  ctx.lineWidth=4;ctx.strokeRect(33,33,564,814);
  ctx.beginPath();ctx.arc(315,440,108,0,Math.PI*2);ctx.fill();ctx.stroke();
  ctx.fillStyle='#fbda9a';ctx.font='64px Georgia';ctx.textAlign='center';ctx.fillText('A',315,460);
 }else{
  ctx.font='bold 76px Georgia';ctx.fillStyle='#aa2339';ctx.textAlign='center';
  for(let i=0;i<2;i++){ctx.fillText('6',50,78);ctx.fillText('♦',50,143);for(const x of [180,450]){ctx.fillText('♦',x,194);ctx.fillText('♦',x,461)}ctx.translate(630,880);ctx.rotate(Math.PI)}
 }
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;return tex
}
const byID=Object.fromEntries(BOM.map(r=>[r[0],r])),objects=[];
for(const p of PARTS){
 const geo=new T.BufferGeometry();
 geo.setAttribute('position',new T.Float32BufferAttribute(p.v,3));geo.setIndex(p.i);geo.computeVertexNormals();
 const hard=!['J1','V1','V3','S4','REF'].includes(p.id)&&!p.name.includes('PCB');
 const material=new T.MeshStandardMaterial({color:p.color,metalness:hard?.77:.05,roughness:hard?.31:.64,side:T.DoubleSide});
 if(p.id==='REF')geo.translate(0,0,61.15);
 const obj=new T.Mesh(geo,material);obj.userData=p;scene.add(obj);objects.push(obj);
 obj.castShadow=true;obj.receiveShadow=true;
 if(p.id==='REF'){
  for(const sign of [-1,1]){
   const plane=new T.Mesh(new T.PlaneGeometry(62.6,87.6),new T.MeshStandardMaterial({map:artwork(sign<0),roughness:.65}));
   plane.position.z=sign*.157;plane.rotation.y=sign<0?Math.PI:0;plane.receiveShadow=true;obj.add(plane);
  }
 }
 const edges=new T.LineSegments(new T.EdgesGeometry(geo,32),new T.LineBasicMaterial({color:0x101c27,transparent:true,opacity:.12}));
 obj.deform=stroke(obj,p);if(!obj.deform)obj.add(edges);
}
const directions={base:[0,0,25],vac:[10,0,103],pad:[32,0,-94],scoop:[-75,0,5],gate:[-75,0,-88],card:[0,-40,-120],slide:[15,92,0],spin:[15,79,-82]};
function render(){renderer.render(scene,camera)}
function fit(){
 let a=root.clientWidth/root.clientHeight;
 let w=Math.max(255,178*a);camera.left=-w;camera.right=w;camera.top=w/a;camera.bottom=-w/a;
 camera.updateProjectionMatrix();renderer.setSize(root.clientWidth,root.clientHeight);render()
}
function mode(){
 let m=$('mode').value;
 let target=m==='nose'?[0,45,-61.15]:m==='jaw'?[0,55,-39]:m==='air'?[0,0,10]:m==='bin'?[-151,0,-25]:[-64,13,5];
 controls.target.set(...target);
 camera.position.set(...target).add(new T.Vector3(...(m==='nose'?[640,-124,37]:m==='jaw'?[650,-420,105]:m==='air'?[470,-690,250]:m==='bin'?[-450,-480,240]:[415,-645,393])));
 camera.zoom=m==='all'?1.09:m==='nose'?10.5:m==='jaw'?2.50:1.44;
 for(const o of objects){
  const g=o.userData.group;
  o.visible=m==='all'||(m==='nose'&&['spin','card'].includes(g))||(m==='jaw'&&['L1','V1','Z1','F4','V3'].includes(o.userData.id)&&g!=='vac')||(m==='jaw'&&o.userData.id==='L1')||({nose:[],jaw:['slide','spin','card'],air:['pad','vac','card'],bin:['scoop','gate']})[m].includes(g);
 }
 const moving=m==='jaw'||m==='nose'; $('motion').style.display=moving?'flex':'none';
 $('explode').value=0;$('explode').disabled=moving;update();fit();controls.update();
 if(moving){pick(PARTS.find(p=>p.id===(m==='nose'?'F3':'R1')));chart()}else pick(PARTS.find(p=>p.id===({all:'L1',air:'V1',bin:'S1'}[m])))
}
function update(){
 const f=$('explode').value/100;
 for(const o of objects){o.deform?.(0,0);o.scale.setScalar(1);o.rotation.set(0,0,0);o.material.transparent=false;o.material.opacity=1;o.position.set(...directions[o.userData.group]).multiplyScalar(f);if(o.userData.id==='REF'){o.position.z-=61.15;o.rotation.y=Math.PI}}
 render()
}
function pick(p){
 const r=byID[p.id]||['REF','','','Deney kartı','','63 × 88 × 0,30 mm'];
 $('part').textContent=p.id+'   /   '+p.name;
 $('desc').textContent=r[3]+' · '+p.kind;
 $('info').textContent=r[5];
 $('vendor').hidden=!r[6];$('vendor').href=r[6]||'#';
 for(const o of objects)o.material.emissive.setHex(o.userData.id===p.id?0x001d1a:0);
 render()
}
let down;
renderer.domElement.onpointerdown=e=>down=[e.clientX,e.clientY];
renderer.domElement.onpointerup=e=>{
 if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return;
 const b=root.getBoundingClientRect(),ray=new T.Raycaster();
 ray.setFromCamera({x:2*(e.clientX-b.left)/b.width-1,y:1-2*(e.clientY-b.top)/b.height},camera);
 const h=ray.intersectObjects(objects.filter(o=>o.visible),false)[0];if(h)pick(h.object.userData)
};
$('mode').onchange=mode;$('reset').onclick=mode;$('explode').oninput=update;
controls.addEventListener('change',render);new ResizeObserver(fit).observe(root);

$('animate').onclick=()=>$('play').click();
$('scrub').oninput=()=>{stop();$('timeline').value=$('scrub').value;chart()};
window.motionFrame=(r,t)=>{
 if(!['jaw','nose'].includes($('mode').value))return;
 $('moment').textContent=t+' ms  ·  '+Math.max(0,r[10]+r[11]).toFixed(2)+' mm açıklık';$('scrub').value=t;
 const q=r[1]*Math.PI/180;
 for(const o of objects){
  const p=o.userData;
  if(!o.visible)continue;
  const g=p.group;
  o.position.set(0,0,0);o.rotation.set(0,0,0);
  if(g==='slide'||g==='spin')o.position.y=12-r[0];
  if(g==='pad')o.position.z=36-r[7];
  o.deform?.(12-r[0],36-r[7]);
  if(g==='card'){
   o.position.fromArray(r,12);
   const v=r.slice(15,24);
   o.quaternion.setFromRotationMatrix(new T.Matrix4().set(...v.slice(0,3),0,...v.slice(3,6),0,...v.slice(6,9),0,0,0,0,1));
  }
  if(g==='spin'){
   const sign=p.name.startsWith('Üst')?1:-1;
   let lift=0;
   if(p.name.includes('pabuç')||p.id==='J1'||p.name.includes('baskı yayı'))lift=sign*(Math.max(0,r[sign===1?10:11])-.15);
   if(p.name.includes('baskı yayı')){
    const anchor=-61.15+sign*5.995;
    o.scale.z=1-lift*sign/4.64;
    lift=anchor*(1-o.scale.z);
   }
   o.rotation.y=q;
   o.position.x=(61.15+lift)*Math.sin(q);
   o.position.z=(61.15+lift)*Math.cos(q)-61.15;
  }
 }
 render()
}
mode();
