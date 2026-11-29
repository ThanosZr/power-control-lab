import {Camera,add,sub} from '../cad_t006/geometry.mjs';
import {prepareScene,pickScene} from './scene.mjs';
import {AssemblyRenderer} from './renderer.mjs';

const $=id=>document.getElementById(id),canvas=document.querySelector('canvas');
let state=null,scene=null,camera=null,renderer=null,selected=null,definition=null,busy=false,active=null,sequence=0,frame=0,drag=null,uploads=0,poseUploads=0;
const poseFields=['tx','ty','tz','qx','qy','qz','qw'];
function status(message,error=false){$('edit-status').textContent=message;$('edit-status').dataset.state=error?'error':'ready';}
function graphics(message){$('graphics-status').textContent=message;}
function redraw(){if(frame||!renderer||!camera)return;frame=requestAnimationFrame(()=>{frame=0;if(!renderer||!camera)return;
  const r=canvas.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,2),w=Math.round(r.width*dpr),h=Math.round(r.height*dpr);if(!w||!h)return;
  if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;camera.resize(w,h);renderer.draw(camera,w,h);
  $('info').textContent=`${scene.instances.length} instances · ${renderer.drawCalls} draw calls · ${uploads+renderer.uploads} mesh uploads · ${poseUploads+renderer.poseUploads} pose uploads`;
  Object.assign(canvas.dataset,{uploads:String(uploads+renderer.uploads),poseUploads:String(poseUploads+renderer.poseUploads),frames:String(renderer.frames),drawCalls:String(renderer.drawCalls),selection:selected??''});
});}
function updateScene(){if(renderer&&scene){renderer.setScene(scene,selected);redraw();}}
function setSelection(id){if(busy)return;selected=id;tree();inspector();updateScene();}
function tree(){if(!state)return;$('tree').replaceChildren(...state.document.instances.map(i=>{
  const li=document.createElement('li'),b=document.createElement('button');b.type='button';b.dataset.edit='';b.dataset.instance=i.id;
  b.textContent=`${i.id}  ·  ${i.part}`;b.setAttribute('aria-pressed',String(selected===i.id));b.onclick=()=>setSelection(i.id);li.append(b);return li;
}));$('selection').textContent=selected?`Selected: ${selected}`:'None';}
function options(el,ids,chosen){el.replaceChildren(...ids.map(id=>{const opt=document.createElement('option');opt.value=id;opt.textContent=id;return opt;}));if(ids.includes(chosen))el.value=chosen;}
function inspector(){if(!state)return;const i=state.document.instances.find(i=>i.id===selected),ids=state.document.parts.map(p=>p.id);
  $('instance-title').textContent=i?`Instance · ${i.id}`:'Instance inspector';options($('part'),ids,i?.part);$('pose').hidden=!i;
  if(i){[...i.transform.translation_mm,...i.transform.quaternion_xyzw].forEach((v,j)=>$(poseFields[j]).value=String(v));
    const resolved=state.instances.find(v=>v.id===i.id);$('instance-info').textContent=`World centroid: (${resolved.center_mm.map(x=>x.toFixed(2)).join(', ')}) mm · ${resolved.volume_mm3.toFixed(3)} mm³`;}
  else $('instance-info').textContent='Select an instance in the viewport or tree.';
  lock(busy);
}
function definitionEditor(){const ids=state.document.parts.map(p=>p.id);if(!ids.includes(definition))definition=ids[0]??null;options($('definition'),ids,definition);
  $('definition-json').value=definition?JSON.stringify(state.document.parts.find(p=>p.id===definition).document,null,2):'';lock(busy);}
function lock(value){busy=value;for(const node of document.querySelectorAll('[data-edit]'))node.disabled=value||!state;$('cancel').disabled=!active;
  if(state&&!value){$('undo').disabled=!state.can_undo;$('redo').disabled=!state.can_redo;$('add').disabled=!state.document.parts.length;$('apply-definition').disabled=!definition;$('clone-definition').disabled=!definition;$('remove-definition').disabled=!definition;}}
function accept(next){
  const prepared=prepareScene(next,scene?.geometries);if(!camera||!scene?.instances.length||!prepared.instances.length)camera=new Camera(prepared.radius,Math.max(1,canvas.clientWidth)/Math.max(1,canvas.clientHeight));
  else{camera.target=add(camera.target,sub(scene.center,prepared.center));camera.radius=prepared.radius;}
  if(!state)selected=next.document.instances[0]?.id??null;else if(!next.document.instances.some(i=>i.id===selected))selected=null;
  state=next;scene=prepared;updateScene();tree();inspector();definitionEditor();
  options($('add-part'),state.document.parts.map(p=>p.id),$('add-part').value);$('document').value=JSON.stringify(state.document,null,2);
  $('revision').textContent=`Revision ${state.revision}`;$('counts').textContent=`${state.document.parts.length} parts / ${state.document.instances.length} instances`;
  $('volume').textContent=`Instance volume sum: ${state.instance_volume_sum_mm3.toFixed(3)} mm³`;
  $('counts').title=`Rebuilt: ${state.regeneration.rebuilt.join(', ')||'none'} · Reused: ${state.regeneration.reused.join(', ')||'none'}`;
}
async function request(url,data){const r=await fetch(url,data===undefined?undefined:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const json=await r.json();if(!r.ok)throw Error(json.error||'Request failed');return json;}
async function command(action,extra={},selectAfter=null){if(busy||!state)return;active=`assembly-${Date.now()}-${++sequence}`;lock(true);status('Applying…');
  try{accept(await request('/api/command',{action,revision:state.revision,request_id:active,...extra}));if(selectAfter&&state.document.instances.some(i=>i.id===selectAfter)){selected=selectAfter;tree();inspector();updateScene();}status('Ready');}
  catch(e){try{const latest=await request('/api/state');if(latest.revision!==state.revision)accept(latest);}catch(_){}status(e.message,true);}
  finally{active=null;lock(false);}}
function edit(fn,selectAfter=null){if(busy||!state)return;try{const next=structuredClone(state.document);fn(next);command('apply',{document:next},selectAfter);}catch(e){status(e.message,true);}}
function numbers(ids){return ids.map(id=>{const v=$(id).valueAsNumber;if(!Number.isFinite(v))throw Error('Invalid numeric field '+id);return v;});}
function freeId(prefix,records){let n=1;while(records.some(r=>r.id===prefix+n))n++;return prefix+n;}
const identity=()=>({translation_mm:[0,0,0],quaternion_xyzw:[0,0,0,1]});
$('pose').onsubmit=e=>{e.preventDefault();edit(doc=>{const i=doc.instances.find(i=>i.id===selected);if(!i)throw Error('No selected instance');i.part=$('part').value;i.transform={translation_mm:numbers(poseFields.slice(0,3)),quaternion_xyzw:numbers(poseFields.slice(3))};});};
$('axis-angle').onclick=()=>{try{const [x,y,z,deg]=numbers(['ax','ay','az','angle']),n=Math.hypot(x,y,z);if(n<1e-12||Math.abs(deg)>360000)throw Error('Invalid axis/angle');const t=deg*Math.PI/360,s=Math.sin(t)/n;[x*s,y*s,z*s,Math.cos(t)].forEach((v,j)=>$(poseFields[j+3]).value=String(v));}catch(e){status(e.message,true);}};
$('add').onclick=()=>{const id=freeId('Instance',state.document.instances);edit(doc=>{const transform=identity();transform.translation_mm[0]=40*doc.instances.length;doc.instances.push({id,part:$('add-part').value,transform});},id);};
$('duplicate').onclick=()=>{const id=freeId('Instance',state.document.instances);edit(doc=>{const i=structuredClone(doc.instances.find(i=>i.id===selected));i.id=id;i.transform.translation_mm[0]+=40;doc.instances.push(i);},id);};
$('remove').onclick=()=>edit(doc=>{doc.instances=doc.instances.filter(i=>i.id!==selected);});
$('definition').onchange=()=>{definition=$('definition').value;definitionEditor();};
$('apply-definition').onclick=()=>edit(doc=>{doc.parts.find(p=>p.id===definition).document=JSON.parse($('definition-json').value);});
$('clone-definition').onclick=()=>edit(doc=>{const p=structuredClone(doc.parts.find(p=>p.id===definition));p.id=freeId('Part',doc.parts);doc.parts.push(p);});
$('remove-definition').onclick=()=>edit(doc=>{doc.parts=doc.parts.filter(p=>p.id!==definition);});
$('apply-document').onclick=()=>{try{command('apply',{document:JSON.parse($('document').value)});}catch(e){status(e.message,true);}};
$('undo').onclick=()=>command('undo');$('redo').onclick=()=>command('redo');
$('cancel').onclick=async()=>{if(active)try{await request('/api/cancel',{request_id:active});}catch(e){status(e.message,true);}};
$('save').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(state.document)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='assembly.cad.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
$('open').onclick=()=>$('file').click();$('file').onchange=async()=>{const f=$('file').files[0];$('file').value='';if(!f)return;if(f.size>65536){status('Assembly exceeds 64 KiB',true);return;}try{command('open',{text:await f.text()});}catch(e){status(e.message,true);}};
function initGraphics(){renderer=new AssemblyRenderer(canvas.getContext('webgl2',{antialias:true,alpha:false}));graphics('WebGL2 · instanced');updateScene();}
const observer=new ResizeObserver(redraw);observer.observe(canvas);
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();if(frame)cancelAnimationFrame(frame);frame=0;if(renderer){uploads+=renderer.uploads;poseUploads+=renderer.poseUploads;}renderer=null;graphics('Context lost · waiting for restore');});
canvas.addEventListener('webglcontextrestored',()=>{try{initGraphics();}catch(e){graphics(e.message);}});
canvas.addEventListener('contextmenu',e=>e.preventDefault());canvas.addEventListener('pointerdown',e=>{if(!camera||drag||![0,1,2].includes(e.button))return;canvas.focus();canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY,moved:false,pan:e.button!==0||e.shiftKey};});
canvas.addEventListener('pointermove',e=>{if(!drag||drag.id!==e.pointerId)return;if(!drag.moved&&Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)<4)return;drag.moved=true;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(drag.pan)camera.pan(dx,dy,canvas.clientHeight);else camera.orbit(dx,dy);drag.x=e.clientX;drag.y=e.clientY;redraw();});
canvas.addEventListener('pointerup',e=>{if(!drag||drag.id!==e.pointerId)return;if(!drag.moved&&!drag.pan&&scene){const r=canvas.getBoundingClientRect();if(r.width&&r.height){const hit=pickScene(scene,camera.ray(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height));setSelection(hit?.instanceId??null);}}drag=null;});
for(const name of ['pointercancel','lostpointercapture'])canvas.addEventListener(name,e=>{if(drag?.id===e.pointerId)drag=null;});
canvas.addEventListener('wheel',e=>{if(camera){e.preventDefault();camera.zoom(e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?canvas.clientHeight:1));redraw();}},{passive:false});
$('fit').onclick=()=>{if(camera){camera.fit();redraw();}};canvas.addEventListener('keydown',e=>{if(e.key.toLowerCase()==='f'){e.preventDefault();$('fit').click();}else if(e.key==='Escape')setSelection(null);});
window.addEventListener('pagehide',e=>{if(e.persisted)return;observer.disconnect();if(frame)cancelAnimationFrame(frame);renderer?.dispose();renderer=null;});
try{initGraphics();}catch(e){graphics(e.message);}
lock(true);request('/api/state').then(next=>{accept(next);status('Ready');}).catch(e=>status(e.message,true)).finally(()=>lock(false));
