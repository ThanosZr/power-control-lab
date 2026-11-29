// Retained, custom WebGL2 assembly renderer. One draw per unique visible geometry.
import {batches} from './scene.mjs';

const VS=`#version 300 es
layout(location=0) in vec3 aPosition;
layout(location=1) in vec3 aNormal;
layout(location=2) in mat4 aModel;
layout(location=6) in float aSelected;
uniform mat4 uView,uProjection;
out vec3 vNormal;
flat out float vSelected;
void main(){vNormal=mat3(aModel)*aNormal;vSelected=aSelected;
gl_Position=uProjection*uView*aModel*vec4(aPosition,1.0);}`;
const FS=`#version 300 es
precision highp float;
in vec3 vNormal;
flat in float vSelected;
out vec4 color;
void main(){vec3 n=normalize(vNormal);float light=.42+.58*max(0.,dot(n,normalize(vec3(.5,-.65,.8))));
color=vec4(mix(vec3(.38,.57,.62),vec3(.20,.49,.91),vSelected)*light,1.);}`;

function shader(g,type,src){const s=g.createShader(type);g.shaderSource(s,src);g.compileShader(s);if(!g.getShaderParameter(s,g.COMPILE_STATUS)){const msg=g.getShaderInfoLog(s);g.deleteShader(s);throw Error(msg)}return s;}
function program(g){const p=g.createProgram();let v,f;try{v=shader(g,g.VERTEX_SHADER,VS);f=shader(g,g.FRAGMENT_SHADER,FS);g.attachShader(p,v);g.attachShader(p,f);g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));return p;}catch(e){g.deleteProgram(p);throw e;}finally{if(v)g.deleteShader(v);if(f)g.deleteShader(f);}}
const same=(a,b)=>a&&a.length===b.length&&a.every((v,i)=>v===b[i]);

export class AssemblyRenderer {
  constructor(gl){
    if(!gl)throw Error('WebGL2 unavailable');this.g=gl;this.program=program(gl);this.resources=new Map();
    this.view=gl.getUniformLocation(this.program,'uView');this.projection=gl.getUniformLocation(this.program,'uProjection');
    this.uploads=0;this.poseUploads=0;this.frames=0;this.drawCalls=0;gl.enable(gl.DEPTH_TEST);gl.clearColor(.95,.97,.96,1);
  }
  create(mesh){
    const g=this.g,vao=g.createVertexArray(),buffers=[];g.bindVertexArray(vao);
    for(const [location,data] of [[0,mesh.positions],[1,mesh.normals]]){const b=g.createBuffer();buffers.push(b);g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);g.enableVertexAttribArray(location);g.vertexAttribPointer(location,3,g.FLOAT,false,0,0);}
    const index=g.createBuffer();buffers.push(index);g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,index);g.bufferData(g.ELEMENT_ARRAY_BUFFER,mesh.indices,g.STATIC_DRAW);
    const pose=g.createBuffer();buffers.push(pose);g.bindBuffer(g.ARRAY_BUFFER,pose);
    for(let i=0;i<5;i++){const loc=i+2;g.enableVertexAttribArray(loc);g.vertexAttribPointer(loc,i===4?1:4,g.FLOAT,false,68,16*i);g.vertexAttribDivisor(loc,1);}
    g.bindVertexArray(null);g.bindBuffer(g.ARRAY_BUFFER,null);this.uploads++;
    return {vao,buffers,pose,count:0,indexCount:mesh.indices.length,capacity:0,data:null};
  }
  release(key){const r=this.resources.get(key);if(r){this.g.deleteVertexArray(r.vao);for(const b of r.buffers)this.g.deleteBuffer(b);this.resources.delete(key);}}
  setScene(scene,selected=null){
    const g=this.g,groups=batches(scene,selected);
    for(const key of this.resources.keys())if(!groups.has(key))this.release(key);
    for(const [key,{mesh,count,data}] of groups){
      let r=this.resources.get(key);if(!r){r=this.create(mesh);this.resources.set(key,r);}
      if(!same(r.data,data)){
        g.bindBuffer(g.ARRAY_BUFFER,r.pose);
        if(r.capacity<data.byteLength){r.capacity=2**Math.ceil(Math.log2(data.byteLength));g.bufferData(g.ARRAY_BUFFER,r.capacity,g.DYNAMIC_DRAW);}
        g.bufferSubData(g.ARRAY_BUFFER,0,data);r.data=data;this.poseUploads++;
      }
      r.count=count;
    }
    g.bindBuffer(g.ARRAY_BUFFER,null);
  }
  draw(camera,width,height){
    if(!width||!height)return;const g=this.g;g.viewport(0,0,width,height);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);this.frames++;this.drawCalls=0;
    const {view,projection}=camera.matrices();g.useProgram(this.program);g.uniformMatrix4fv(this.view,false,view);g.uniformMatrix4fv(this.projection,false,projection);
    for(const r of this.resources.values()){g.bindVertexArray(r.vao);g.drawElementsInstanced(g.TRIANGLES,r.indexCount,g.UNSIGNED_INT,0,r.count);this.drawCalls++;}
    g.bindVertexArray(null);
  }
  dispose(){for(const key of this.resources.keys())this.release(key);if(this.program)this.g.deleteProgram(this.program);this.program=null;}
}
