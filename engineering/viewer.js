import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
const $=s=>document.getElementById(s), root=$('model');
const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
root.appendChild(renderer.domElement);
renderer.setPixelRatio(Math.min(2,window.devicePixelRatio));
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,5000);
camera.up.set(0,0,1);
const controls=new OrbitControls(camera,renderer.domElement);
controls.enablePan=true;controls.zoomToCursor=true;
scene.add(new T.HemisphereLight(0xfffaff,0x8294aa,1.8));
for(const [x,y,z,v] of [[2,3,4,2.4],[-3,-1,2,1.35],[1,-3,-1,.9]]){
 const key=new T.DirectionalLight(0xffffff,v);key.position.set(x,y,z);scene.add(key);
}
const byID=Object.fromEntries(BOM.map(r=>[r[0],r])),objects=[];
for(const p of PARTS){
 const geo=new T.BufferGeometry();
 geo.setAttribute('position',new T.Float32BufferAttribute(p.v,3));geo.setIndex(p.i);geo.computeVertexNormals();
 const material=new T.MeshStandardMaterial({color:p.color,metalness:.27,roughness:.48,side:T.DoubleSide});
 const obj=new T.Mesh(geo,material);obj.userData=p;scene.add(obj);objects.push(obj);
 const edges=new T.LineSegments(new T.EdgesGeometry(geo,32),new T.LineBasicMaterial({color:0x101c27,transparent:true,opacity:.27}));
 obj.add(edges);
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
 let target=m==='jaw'?[0,55,-39]:m==='air'?[0,0,10]:m==='bin'?[-151,0,-25]:[-64,13,5];
 controls.target.set(...target);
 camera.position.set(...target).add(new T.Vector3(...(m==='jaw'?[650,-450,170]:m==='air'?[470,-690,250]:m==='bin'?[-450,-480,240]:[415,-645,393])));
 camera.zoom=m==='all'?1.09:m==='jaw'?1.95:1.44;
 for(const o of objects){
  const g=o.userData.group;
  o.visible=m==='all'||(m==='jaw'&&['L1','V1','Z1','F4','V3'].includes(o.userData.id)&&g!=='vac')||(m==='jaw'&&o.userData.id==='L1')||({jaw:['slide','spin','card'],air:['pad','vac','card'],bin:['scoop','gate']})[m].includes(g);
 }
 $('motion').style.display=m==='jaw'?'flex':'none';
 $('explode').value=0;$('explode').disabled=m==='jaw';update();fit();controls.update();
 if(m==='jaw'){pick(PARTS.find(p=>p.id==='R1'));chart()}
}
function update(){
 const f=$('explode').value/100;
 for(const o of objects){o.rotation.set(0,0,0);o.material.transparent=false;o.material.opacity=1;o.position.set(...directions[o.userData.group]).multiplyScalar(f)}
 render()
}
function pick(p){
 const r=byID[p.id]||['REF','','','Deney kartı','','63 × 88 × 0,30 mm'];
 $('part').textContent=p.id+'   /   '+p.name;
 $('desc').textContent=r[3]+' · '+p.kind;
 $('info').textContent=r[5];
 $('vendor').hidden=!r[6];$('vendor').href=r[6]||'#';
 for(const o of objects)o.material.emissive.setHex(o.userData.id===p.id?0x006f69:0);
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
controls.addEventListener('change',render);new ResizeObserver(fit).observe(root);mode();pick(PARTS.find(p=>p.id==='L1'));

$('animate').onclick=()=>$('play').click();
$('scrub').oninput=()=>{stop();$('timeline').value=$('scrub').value;chart()};
window.motionFrame=(r,t)=>{
 if($('mode').value!=='jaw')return;
 $('moment').textContent=t+' ms';$('scrub').value=t;
 const q=r[1]*Math.PI/180;
 for(const o of objects){
  const p=o.userData;
  if(!o.visible)continue;
  const g=p.group;
  o.position.set(0,0,0);o.rotation.set(0,0,0);
  if(g==='slide'||g==='spin')o.position.y=12-r[0];
  if(g==='pad')o.position.z=36-r[7];
  if(p.id==='L1'){o.material.transparent=true;o.material.opacity=.26}
  if((g==='spin'&&p.id!=='E1')||g==='card'){
   let lift=0;
   if(p.name==='Yuvarlatılmış parmak'||p.name==='Silikon temas pedi'){
     o.geometry.computeBoundingBox();
     if(o.geometry.boundingBox.min.z>-61.15)lift=r[10]-.30;
   }
   o.rotation.y=q;
   o.position.x=(61.15+lift)*Math.sin(q);
   o.position.z=(61.15+lift)*Math.cos(q)-61.15;
  }
 }
 render()
}
