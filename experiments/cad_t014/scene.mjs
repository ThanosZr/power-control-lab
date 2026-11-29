// Reuse immutable native meshes and instance poses; no CPU vertex replication.
import {add,sub,dot,mul,cross,prepareMesh,pick} from '../cad_t006/geometry.mjs';

export function rotation(m,p){return [0,1,2].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]);}
export function inverseRotation(m,p){return [0,4,8].map(i=>m[i]*p[0]+m[i+1]*p[1]+m[i+2]*p[2]);}
export function rigidMatrix(m){
  if(!Array.isArray(m)||m.length!==16||m.some(v=>!Number.isFinite(v))||
      [3,7,11].some(i=>Math.abs(m[i])>1e-9)||Math.abs(m[15]-1)>1e-9||Math.hypot(...m.slice(12,15))>1e5*(1+1e-12))throw Error('Invalid placement matrix');
  const x=m.slice(0,3),y=m.slice(4,7),z=m.slice(8,11);
  if([x,y,z].some(v=>Math.abs(dot(v,v)-1)>1e-8)||Math.abs(dot(x,y))>1e-8||Math.abs(dot(x,z))>1e-8||Math.abs(dot(y,z))>1e-8||Math.abs(dot(cross(x,y),z)-1)>1e-8)throw Error('Placement must be a proper rotation');
  return m;
}

export function prepareScene(snapshot,previous=new Map()){
  const {meshes,parts,instances}=snapshot;
  if(!meshes||!parts||!Array.isArray(instances)||instances.length>64||Object.keys(meshes).length>8||Object.keys(parts).length>8)throw Error('Invalid assembly scene');
  const geometries=new Map();
  for(const [key,raw] of Object.entries(meshes)){
    if(!/^[0-9a-f]{64}$/.test(key)||raw.geometry_key!==key)throw Error('Invalid geometry identity');
    geometries.set(key,previous.get(key)??prepareMesh(raw));
  }
  const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity],seen=new Set();
  const placed=instances.map(i=>{
    if(typeof i.id!=='string'||seen.has(i.id)||!Object.hasOwn(parts,i.part)||parts[i.part].geometry_key!==i.geometry_key||!geometries.has(i.geometry_key))throw Error('Invalid instance reference');
    seen.add(i.id);const mesh=geometries.get(i.geometry_key),m=rigidMatrix(i.world_from_part);
    const center=add(rotation(m,mesh.center),m.slice(12,15));
    for(let j=0;j<3;j++){min[j]=Math.min(min[j],center[j]-mesh.radius);max[j]=Math.max(max[j],center[j]+mesh.radius)}
    return {id:i.id,part:i.part,key:i.geometry_key,mesh,m,center};
  });
  // Rebase assembly positions around a scene origin for GPU Float32 precision.
  const center=placed.length?mul(add(min,max),.5):[0,0,0];
  const radius=placed.length?Math.max(...placed.map(i=>Math.hypot(...sub(i.center,center))+i.mesh.radius)):1;
  for(const i of placed){i.offset=sub(i.center,center);i.model=i.m.slice();i.model.splice(12,3,...i.offset)}
  return {geometries,instances:placed,center,radius,triangles:placed.reduce((n,i)=>n+i.mesh.triangleCount,0)};
}

export function batches(scene,selected){
  const groups=new Map();
  for(const i of scene.instances){if(!groups.has(i.key))groups.set(i.key,[]);groups.get(i.key).push(i);}
  return new Map([...groups].map(([key,list])=>[key,{mesh:list[0].mesh,count:list.length,
    data:new Float32Array(list.flatMap(i=>[...i.model,i.id===selected?1:0]))}]));
}

export function pickScene(scene,ray){
  let best=null;
  for(const i of scene.instances){
    // A conservative bounding sphere avoids triangle walks on distant instances.
    const o=sub(ray.origin,i.offset),along=dot(o,ray.direction),d2=dot(o,o)-along*along;
    if(d2>i.mesh.radius*i.mesh.radius+1e-7||-along+Math.sqrt(Math.max(0,i.mesh.radius*i.mesh.radius-d2))<=0)continue;
    const hit=pick(i.mesh,{origin:inverseRotation(i.m,o),direction:inverseRotation(i.m,ray.direction)});
    // Proper rotation preserves the ray's distance. Stable document order breaks ties.
    if(hit&&(!best||hit.distance<best.distance))best={...hit,instanceId:i.id,partId:i.part};
  }
  return best;
}
