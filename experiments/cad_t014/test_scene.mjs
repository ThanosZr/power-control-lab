import test from 'node:test';
import assert from 'node:assert/strict';
import {batches,prepareScene,pickScene,rigidMatrix,rotation,inverseRotation} from './scene.mjs';
import {AssemblyRenderer} from './renderer.mjs';
import {Camera} from '../cad_t006/geometry.mjs';

const key='a'.repeat(64),raw={kind:'native-feature-mesh',version:1,units:'mm',feature_id:'solid',brep_valid:true,geometry_key:key,
  vertices:[[-1,-1,0],[1,-1,0],[0,1,0]],triangles:[[0,1,2]]};
const I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const R=[0,1,0,0,-1,0,0,0,0,0,1,0,20,0,0,1];
const instance=(id,m)=>({id,part:'P',geometry_key:key,world_from_part:m});
const scene=instances=>({parts:{P:{geometry_key:key}},meshes:{[key]:raw},instances});

test('strict proper rotations, column-major inverse',()=>{
  assert.deepEqual(rotation(R,[2,3,4]),[-3,2,4]);assert.deepEqual(inverseRotation(R,[-3,2,4]),[2,3,4]);assert.equal(rigidMatrix(R),R);
  for(const bad of [[...I.slice(0,15),0],[-1,...I.slice(1)],[2,...I.slice(1)],[...I.slice(0,4),.1,...I.slice(5)]])assert.throws(()=>rigidMatrix(bad));
});
test('shared geometry CPU preparation, instancing, pose-only and selection data',()=>{
  const a=prepareScene(scene([instance('a',I),instance('b',R)]));const g=a.geometries.get(key);
  assert.equal(a.instances[0].mesh,a.instances[1].mesh);assert.equal(a.triangles,2);
  const groups=batches(a,'b');assert.equal(groups.size,1);const batch=groups.get(key);assert.equal(batch.count,2);assert.equal(batch.data.length,34);assert.equal(batch.data[16],0);assert.equal(batch.data[33],1);
  const m=R.slice();m[12]=50;const b=prepareScene(scene([instance('a',I),instance('b',m)]),a.geometries);
  assert.equal(b.geometries.get(key),g);assert.notDeepEqual(batches(b,'b').get(key).data,batch.data);assert.ok(b.radius>a.radius);
});
test('local picking on repeated rotated instances, nearest with shared geometry',()=>{
  const aa=prepareScene(scene([instance('a',I),instance('b',R)]));
  for(const i of aa.instances){const ray={origin:[i.offset[0],i.offset[1],10],direction:[0,0,-1]};assert.equal(pickScene(aa,ray).instanceId,i.id);}
  assert.equal(pickScene(aa,{origin:[0,100,10],direction:[0,0,-1]}),null);
  const high=I.slice();high[14]=4;const bb=prepareScene(scene([instance('base',I),instance('high',high)]));
  const top=bb.instances[1];assert.equal(pickScene(bb,{origin:[top.offset[0],top.offset[1],10],direction:[0,0,-1]}).instanceId,'high');
  const tie=prepareScene(scene([instance('first',I),instance('second',I)]));assert.equal(pickScene(tie,{origin:[0,0,5],direction:[0,0,-1]}).instanceId,'first');
});
test('invalid references and empty scene',()=>{
  assert.throws(()=>prepareScene(scene([instance('a',I),instance('a',R)])),/reference/);
  assert.throws(()=>prepareScene(scene([{...instance('a',I),part:'missing'}])),/reference/);
  const empty=prepareScene({parts:{},meshes:{},instances:[]});assert.equal(empty.radius,1);assert.equal(batches(empty,null).size,0);assert.equal(pickScene(empty,{origin:[0,0,1],direction:[0,0,-1]}),null);
});
test('64 poses share one draw and three retained mesh buffers; camera never uploads',()=>{
  const calls=[],gl=new Proxy({}, {get(_,name){
    if(typeof name!=='string')return undefined;
    if(name.toUpperCase()===name)return name;
    if(name.startsWith('create')||name==='getUniformLocation')return()=>({name});
    if(name==='getShaderParameter'||name==='getProgramParameter')return()=>true;
    return(...args)=>calls.push([name,...args]);
  }});
  const r=new AssemblyRenderer(gl),c=new Camera(100,1.4),count=name=>calls.filter(x=>x[0]===name).length;
  const records=Array.from({length:64},(_,i)=>{const m=I.slice();m[12]=i*10;return instance('i'+i,m);});
  const a=prepareScene(scene(records));r.setScene(a,'i1');assert.equal(r.uploads,1);assert.equal(r.poseUploads,1);
  assert.equal(count('bufferData'),4);assert.equal(count('vertexAttribDivisor'),5);r.draw(c,800,600);c.zoom(-120);r.draw(c,800,600);c.orbit(100,20);r.draw(c,800,600);
  assert.equal(count('bufferData'),4);assert.equal(count('bufferSubData'),1);assert.equal(r.drawCalls,1);
  assert.deepEqual(calls.filter(x=>x[0]==='drawElementsInstanced'),Array(3).fill(['drawElementsInstanced','TRIANGLES',3,'UNSIGNED_INT',0,64]));
  records[4].world_from_part[13]=10;r.setScene(prepareScene(scene(records),a.geometries),'i2');assert.equal(r.uploads,1);assert.equal(r.poseUploads,2);assert.equal(count('bufferData'),4);
  r.setScene(prepareScene(scene([]),a.geometries));assert.equal(count('deleteBuffer'),4);assert.equal(count('deleteVertexArray'),1);
  r.dispose();assert.equal(count('deleteProgram'),1);
});
