import * as THREE from 'three';
import {junctionName} from './junctions.mjs';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {PLYLoader} from 'three/addons/loaders/PLYLoader.js';
const $=id=>document.getElementById(id),view=$('view'),message=$('message');
function msg(s){message.hidden=!s;message.textContent=s||'';}
let renderer;
try{renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance'});}
catch(e){msg('无法初始化 WebGL：'+e.message);throw e;}
renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.setSize(innerWidth,innerHeight);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.NoToneMapping;view.appendChild(renderer.domElement);
const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(75,innerWidth/innerHeight,.05,500),sphere=new THREE.Mesh(new THREE.SphereGeometry(50,96,64),new THREE.MeshBasicMaterial({side:THREE.BackSide,color:0xffffff}));sphere.geometry.scale(-1,1,1);sphere.material.side=THREE.FrontSide;scene.add(sphere);
const cloudScene=new THREE.Scene();cloudScene.background=new THREE.Color('#17232b');const cloudCamera=new THREE.PerspectiveCamera(55,innerWidth/innerHeight,.01,1000);cloudCamera.position.set(12,8,12);const orbit=new OrbitControls(cloudCamera,renderer.domElement);orbit.enabled=false;orbit.enableDamping=true;
let data=null,ix=0,px=0,fx=0,yaw=0,pitch=0,mode='pano',drag=null,serial=0,cloudObj=null,texture=null,loading=false;
const textureLoader=new THREE.TextureLoader();
function current(){return data?.groups[ix]?.positions[px];}
function populate(){const i=$('intersection'),p=$('position');i.replaceChildren();p.replaceChildren();for(let [n,g] of data.groups.entries()){let o=new Option('路口 '+g.id+' · '+junctionName(g.id)+'（'+g.count+' 帧）',String(n));i.add(o);}i.value=String(ix);for(let [n,g] of data.groups[ix].positions.entries())p.add(new Option('位置类别 '+g.id+'（'+g.frames.length+' 帧）',String(n)));p.value=String(px);}
async function frame(){if(!current())return;let pos=current(),f=pos.frames[fx],id=++serial;loading=true;msg('正在加载原始照片…');try{let tex=await textureLoader.loadAsync('./data/image/'+encodeURIComponent(f.file));if(id!==serial){tex.dispose();return;}tex.colorSpace=THREE.SRGBColorSpace;texture?.dispose();texture=tex;sphere.material.map=tex;sphere.material.needsUpdate=true;loading=false;msg('');$('frame').textContent='路口 '+data.groups[ix].id+' · '+junctionName(data.groups[ix].id)+' · 位置类别 '+pos.id+' · '+(fx+1)+' / '+pos.frames.length+' · '+f.file;document.title='同济嘉定实景 · '+f.file;}catch(e){if(id===serial){loading=false;msg('该照片加载失败，请重新运行准备程序。');}}}
function change(d){if(!current()||mode!=='pano')return;let n=current().frames.length;fx=(fx+d+n)%n;frame();}
$('intersection').onchange=e=>{ix=Number(e.target.value);px=fx=0;populate();frame();};
$('position').onchange=e=>{px=Number(e.target.value);fx=0;frame();};
$('prev').onclick=()=>change(-1);$('next').onclick=()=>change(1);$('reset').onclick=()=>{if(mode==='pano'){yaw=pitch=0;camera.fov=75;camera.updateProjectionMatrix();}else{orbit.reset();}};
function switchMode(m){mode=m;orbit.enabled=m==='cloud';$('back').hidden=m!=='cloud';for(let id of ['intersection','position','prev','next'])$(id).disabled=m==='cloud'||!data;if(m==='pano'){msg(loading?'正在加载原始照片…':'');if(current())frame();}}
$('back').onclick=()=>switchMode('pano');
$('cloud').onchange=async e=>{let f=e.target.files[0];if(!f)return;try{let g=new PLYLoader().parse(await f.arrayBuffer());if(!g.attributes.position?.count)throw Error('没有点云顶点');g.computeBoundingBox();const c=g.boundingBox.getCenter(new THREE.Vector3()),size=g.boundingBox.getSize(new THREE.Vector3()).length();if(!Number.isFinite(size)||size<=0)throw Error('无效坐标');g.translate(-c.x,-c.y,-c.z);g.scale(20/size,20/size,20/size);if(cloudObj){cloudScene.remove(cloudObj);cloudObj.geometry.dispose();cloudObj.material.dispose();}cloudObj=new THREE.Points(g,new THREE.PointsMaterial({size:.035,vertexColors:!!g.attributes.color,color:0xffffff,sizeAttenuation:true}));cloudScene.add(cloudObj);cloudCamera.position.set(12,8,12);orbit.target.set(0,0,0);orbit.update();orbit.saveState();switchMode('cloud');msg('');$('frame').textContent='实景稀疏点云 · '+g.attributes.position.count.toLocaleString()+' 点 · 相对坐标（非校园绝对位置）';}catch(e){msg('点云读取失败：'+e.message);}finally{e.target.value='';}};
renderer.domElement.addEventListener('pointerdown',e=>{if(mode!=='pano')return;drag=[e.clientX,e.clientY];renderer.domElement.setPointerCapture(e.pointerId);});
renderer.domElement.addEventListener('pointermove',e=>{if(mode!=='pano'||!drag)return;yaw-=(e.clientX-drag[0])*.004;pitch=THREE.MathUtils.clamp(pitch+(e.clientY-drag[1])*.004,-1.53,1.53);drag=[e.clientX,e.clientY];});
for(let k of ['pointerup','pointercancel','lostpointercapture'])renderer.domElement.addEventListener(k,()=>drag=null);
renderer.domElement.addEventListener('wheel',e=>{if(mode!=='pano')return;e.preventDefault();camera.fov=THREE.MathUtils.clamp(camera.fov+e.deltaY*.035,35,100);camera.updateProjectionMatrix();},{passive:false});
addEventListener('keydown',e=>{if(mode!=='pano'||['SELECT','INPUT','BUTTON'].includes(document.activeElement?.tagName))return;if(e.code==='ArrowLeft')change(-1);if(e.code==='ArrowRight')change(1);});
addEventListener('resize',()=>{camera.aspect=cloudCamera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();cloudCamera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);});
function animate(){requestAnimationFrame(animate);if(mode==='cloud'){orbit.update();renderer.render(cloudScene,cloudCamera);}else{camera.rotation.set(pitch,yaw,0,'YXZ');renderer.render(scene,camera);}}
try{let r=await fetch('./data/index.json');if(!r.ok)throw Error('没有下载数据');data=await r.json();if(!data.groups?.length)throw Error('索引为空');populate();await frame();}catch(e){for(let id of ['intersection','position','prev','next'])$(id).disabled=true;msg('尚未准备真实影像。\n请关闭窗口后运行 setup.bat，自动获取原作者的研究数据。\n'+e.message);}
window.realityDiagnostics=()=>({images:data?.image_count||0,intersections:data?.intersection_count||0,mode,loaded:!!texture,frame:current()?.frames[fx]?.file||null});animate();
