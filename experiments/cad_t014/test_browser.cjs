const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {chromium}=require('playwright');
const fs=require('node:fs');

(async()=>{
  const child=spawn(process.env.PYTHON||'python',['-m','experiments.cad_t014.server','--port','0'],{stdio:['ignore','pipe','inherit']});let browser;
  try{
    const url=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('Startup deadline')),70000);let data='';child.once('error',e=>{clearTimeout(timer);reject(e)});child.once('exit',code=>{clearTimeout(timer);reject(Error('Server exit '+code))});child.stdout.on('data',s=>{data+=s;if(data.includes('\n')){clearTimeout(timer);resolve(data.trim().split('\n')[0]);}});});
    browser=await chromium.launch({headless:true,executablePath:process.env.CAD_CHROMIUM||undefined,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
    const page=await browser.newPage({viewport:{width:1280,height:920}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.addInitScript(()=>{const proto=WebGL2RenderingContext.prototype,draw=proto.drawElementsInstanced;window.drawCounts=[];window.glErrors=[];proto.drawElementsInstanced=function(...a){const r=draw.apply(this,a);window.drawCounts.push(a[4]);const err=this.getError();if(err)window.glErrors.push(err);return r;};});
    await page.goto(url);const canvas=page.locator('canvas');
    const ready=n=>page.waitForFunction(n=>document.querySelector('#edit-status').textContent==='Ready'&&document.querySelector('#revision').textContent===`Revision ${n}`,n,{timeout:70000});
    const data=async()=>page.evaluate(async()=>(await fetch('/api/state')).json());
    const uploads=n=>page.waitForFunction(n=>document.querySelector('canvas').dataset.uploads===String(n),n);
    const selection=id=>page.waitForFunction(id=>document.querySelector('canvas').dataset.selection===id,id);
    const clicks=id=>page.locator(`[data-instance="${id}"]`).click();
    const expectError=()=>page.waitForFunction(()=>document.querySelector('#edit-status').dataset.state==='error',null,{timeout:70000});
    await ready(0);await uploads(2);assert.equal(await canvas.getAttribute('data-draw-calls'),'2');
    assert.deepEqual((await page.evaluate(()=>window.drawCounts.slice(-2))).sort(),[1,2]);
    let s=await data();assert.equal(Object.keys(s.meshes).length,2);assert.equal(s.instances.length,3);assert.equal(s.instances[0].geometry_key,s.instances[1].geometry_key);
    // Select a rotated instance by its projected center, using the real canvas pointer path.
    const point=await page.evaluate(async()=>{
      const {prepareScene}=await import('./scene.mjs'),{Camera,dot,sub}=await import('../cad_t006/geometry.mjs');
      const scene=prepareScene(await (await fetch('/api/state')).json()),r=document.querySelector('canvas').getBoundingClientRect(),cam=new Camera(scene.radius,r.width/r.height);
      const i=scene.instances.find(i=>i.id==='BlockB'),b=cam.basis(),v=sub(i.offset,b.eye),depth=dot(v,b.forward),t=Math.tan(cam.fov/2);
      return {x:r.width*(1+dot(v,b.right)/(depth*t*cam.aspect))/2,y:r.height*(1-dot(v,b.up)/(depth*t))/2};
    });
    await canvas.click({position:point});await selection('BlockB');assert.match(await page.locator('#instance-title').textContent(),/BlockB/);
    const poseBefore=await canvas.getAttribute('data-pose-uploads'),frame=Number(await canvas.getAttribute('data-frames'));
    await canvas.hover();await page.mouse.wheel(0,-120);await page.waitForFunction(f=>Number(document.querySelector('canvas').dataset.frames)>f,frame);await uploads(2);assert.equal(await canvas.getAttribute('data-pose-uploads'),poseBefore);
    await page.locator('#tx').fill('88');await page.locator('#apply-pose').click();await ready(1);await uploads(2);
    s=await data();assert.deepEqual(s.regeneration.rebuilt,[]);assert.deepEqual(s.regeneration.reused,['Block','Pin']);assert.ok(Math.abs(s.instances[1].center_mm[0]-78)<1e-8);
    await page.waitForFunction(n=>Number(document.querySelector('canvas').dataset.poseUploads)>Number(n),poseBefore);
    await page.locator('#qw').fill('2');await page.locator('#apply-pose').click();await expectError();assert.equal((await data()).revision,1);await uploads(2);
    await clicks('BlockB');await page.locator('#pose details summary').click();await page.locator('#angle').fill('180');await page.locator('#axis-angle').click();await page.locator('#apply-pose').click();await ready(2);await uploads(2);
    s=await data();assert.ok(Math.abs(s.instances[1].center_mm[0]-73)<1e-8);assert.ok(Math.abs(s.instances[1].center_mm[1])<1e-8);
    await page.locator('#duplicate').click();await ready(3);await uploads(2);await selection('Instance1');assert.equal((await data()).instances.length,4);
    await page.locator('#undo').click();await ready(4);await uploads(2);assert.equal((await data()).instances.length,3);
    await page.locator('#redo').click();await ready(5);await uploads(2);assert.equal((await data()).instances.length,4);
    await page.locator('#add').click();await ready(6);await uploads(2);await selection('Instance2');await page.locator('#remove').click();await ready(7);await uploads(2);assert.equal((await data()).instances.length,4);
    // Edit one actual native part definition; every reference updates, independent pin unchanged.
    await page.locator('details').filter({hasText:'Part definitions · native feature JSON'}).locator('summary').click();
    await page.locator('#definition').selectOption('Block');const definition=JSON.parse(await page.locator('#definition-json').inputValue());definition.features[1].depth_mm=12;
    await page.locator('#definition-json').fill(JSON.stringify(definition));await page.locator('#apply-definition').click();await ready(8);await uploads(3);
    s=await data();assert.deepEqual(s.regeneration,{rebuilt:['Block'],reused:['Pin']});assert.equal(s.instances.filter(i=>i.part==='Block').length,3);assert.ok(s.instances.filter(i=>i.part==='Block').every(i=>Math.abs(i.volume_mm3-7200)<1e-6));
    await page.locator('#remove-definition').click();await expectError();assert.equal((await data()).revision,8);await uploads(3);
    definition.features[1].depth_mm=25;await page.locator('#definition-json').fill(JSON.stringify(definition));await page.locator('#apply-definition').click();
    await page.waitForFunction(async()=>Boolean((await(await fetch('/api/activity')).json()).active));await page.locator('#cancel').click();
    await page.waitForFunction(()=>document.querySelector('#edit-status').dataset.state==='error'&&document.querySelector('#edit-status').textContent.toLowerCase().includes('cancel'),null,{timeout:70000});
    assert.equal((await data()).revision,8);await uploads(3);
    const download=page.waitForEvent('download');await page.locator('#save').click();const saved=await (await download).path(),json=JSON.parse(fs.readFileSync(saved,'utf8'));
    assert.equal(json.kind,'cad-assembly');assert.equal(json.schema,1);assert.equal(json.instances.length,4);assert.ok(!('meshes' in json));
    await page.locator('#file').setInputFiles(saved);await ready(9);await uploads(3);
    assert.deepEqual((await data()).document,json);await page.locator('#fit').click();await clicks('BlockB');await selection('BlockB');
    fs.mkdirSync('ui-out',{recursive:true});await page.screenshot({path:'ui-out/cad_t014_assemblies.png'});
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>window.glErrors),[]);
    console.log('T014 real native assembly, shared GPU instancing, rotated picking, rigid pose, definition edit, rollback/cancel and save/open PASS');
  }finally{if(browser)await browser.close();if(child.exitCode===null){child.kill();await once(child,'exit');}}
})().catch(e=>{console.error(e);process.exitCode=1;});
