// Real offline browser regression, CDP only, no npm dependencies.
import {spawn} from 'node:child_process';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const [browser,url,scratch,mode='3d']=process.argv.slice(2);
if(!browser||!url||!scratch) throw Error('Usage: node check_consensus_viewer.mjs BROWSER LOOPBACK_URL NEW_SCRATCH');
if(!['127.0.0.1','localhost'].includes(new URL(url).hostname)) throw Error('Loopback preview only');
await mkdir(scratch,{recursive:false});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let logs='', ws, seq=0, session;
const pending=new Map(), exceptions=[];
const chrome=spawn(browser,['--headless=new','--no-sandbox','--disable-dev-shm-usage',
  '--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking',
  '--disable-component-update','--disable-extensions','--disable-sync','--no-first-run','--no-default-browser-check',
  '--disable-breakpad','--disable-crash-reporter','--password-store=basic','--remote-debugging-port=0',
  '--user-data-dir='+join(scratch,'profile'),'--disk-cache-dir='+join(scratch,'cache'),'about:blank'],
  {env:{...process.env,XDG_CONFIG_HOME:join(scratch,'config'),XDG_CACHE_HOME:join(scratch,'xdg-cache')}});
chrome.stderr.on('data',chunk=>logs+=chunk);
function command(method,params={},page=true) {
  const id=++seq;
  return new Promise((resolve,reject)=>{
    const timeout=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout: '+method));},15000);
    pending.set(id,{resolve:value=>{clearTimeout(timeout);resolve(value);},reject});
    ws.send(JSON.stringify({id,method,params,...(page?{sessionId:session}:{})}));
  });
}
const evaluate=async expression=>{
  const result=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
};
async function until(expression) {
  for(let n=0;n<80;n++){if(await evaluate(expression))return;await delay(100);}
  const detail=mode==='mesh'?await evaluate('({frame:app?.frame,time:app?.video?.currentTime,seeking:app?.video?.seeking,error:app?.error,status:document.getElementById("status")?.textContent})'):null;
  throw Error('Browser condition not reached: '+expression+' '+JSON.stringify(detail));
}
try {
  for(let n=0;n<100&&!logs.includes('DevTools listening on ');n++) {if(chrome.exitCode!==null)throw Error(logs);await delay(100);}
  const endpoint=logs.match(/DevTools listening on (ws:\/\/\S+)/)?.[1];
  if(!endpoint)throw Error('Browser not ready: '+logs);
  ws=new WebSocket(endpoint);await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
  ws.onmessage=event=>{
    const data=JSON.parse(event.data);
    if(data.method==='Runtime.exceptionThrown')exceptions.push(data.params);
    const item=pending.get(data.id);
    if(item){pending.delete(data.id);data.error?item.reject(Error(JSON.stringify(data.error))):item.resolve(data.result);}
  };
  const target=await command('Target.createTarget',{url:'about:blank'},false);
  session=(await command('Target.attachToTarget',{targetId:target.targetId,flatten:true},false)).sessionId;
  await command('Runtime.enable');await command('Page.enable');
  await command('Emulation.setDeviceMetricsOverride',{width:1400,height:1000,deviceScaleFactor:1,mobile:false});
  await command('Page.navigate',{url});
  if(mode==='mesh') {
    await until('typeof app!=="undefined" && app?.frame===0 && app.video.readyState>=2');
    await evaluate('app.controls.enableDamping=false');
    const initial=await evaluate('({triangles:app.mesh.geometry.drawRange.count/3,vertices:app.mesh.geometry.attributes.position.count,geometryType:app.mesh.type,camera:app.camera.position.toArray(),source:app.source,renderer:app.renderer.info.render.triangles})');
    assert.equal(initial.geometryType,'Mesh');assert.equal(initial.vertices,65536);assert.ok(initial.triangles>10000&&initial.renderer>10000);
    const rect=await evaluate('(()=>{const r=document.getElementById("stage").getBoundingClientRect();return {x:r.x+r.width*.45,y:r.y+r.height*.5}})()');
    async function drag(button,dx,dy){
      await command('Input.dispatchMouseEvent',{type:'mousePressed',...rect,button,buttons:button==='left'?1:2,clickCount:1});
      await command('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x+dx,y:rect.y+dy,button,buttons:button==='left'?1:2});
      await command('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x+dx,y:rect.y+dy,button,buttons:0,clickCount:1});
    }
    await drag('left',65,10);const orbit=await evaluate('app.camera.position.toArray()');assert.notDeepEqual(orbit,initial.camera);
    const target=await evaluate('app.controls.target.toArray()');await drag('right',15,10);assert.notDeepEqual(await evaluate('app.controls.target.toArray()'),target);
    const distance=await evaluate('app.camera.position.distanceTo(app.controls.target)');
    await command('Input.dispatchMouseEvent',{type:'mouseWheel',...rect,deltaX:0,deltaY:-100});await delay(100);
    assert.notEqual(await evaluate('app.camera.position.distanceTo(app.controls.target)'),distance);
    const retained=await evaluate('app.camera.position.toArray()'),samples=[];
    for(const frame of [25,50,75,99]){
      await evaluate(`app.seek(${frame})`);await until(`app.frame===${frame}&&!app.video.seeking`);await delay(80);
      const s=await evaluate('({frame:app.frame,source:app.source,triangles:app.mesh.geometry.drawRange.count/3,camera:app.camera.position.toArray(),resident:app.cache.size,geometries:app.renderer.info.memory.geometries,position:app.mesh.geometry.attributes.position.array[45000]})');
      assert.ok(s.camera.every((v,i)=>Math.abs(v-retained[i])<1e-8));assert.ok(s.resident<=2&&s.geometries===1);samples.push(s);
    }
    assert.equal(new Set(samples.map(s=>s.source)).size,4);assert.ok(new Set(samples.map(s=>s.position)).size>1);
    await evaluate('app.seek(0);app.reset()');await until('app.frame===0&&!app.video.seeking');
    await evaluate('app.video.muted=true;app.video.play()');await delay(1500);
    assert.ok(await evaluate('app.video.currentTime>.8&&app.frame>15'));await evaluate('app.pause()');
    await evaluate('app.seek(40);app.reset()');await until('app.frame===40&&!app.video.seeking');await delay(150);
    let capture=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});await writeFile(join(scratch,'mesh.png'),Buffer.from(capture.data,'base64'));
    await evaluate('document.getElementById("side").click()');await delay(150);
    capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mesh-side.png'),Buffer.from(capture.data,'base64'));
    await evaluate('document.getElementById("wire").click()');assert.ok(await evaluate('app.mesh.material.wireframe&&app.mesh.material.map===null'));await delay(150);
    capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mesh-wire.png'),Buffer.from(capture.data,'base64'));
    assert.equal(exceptions.length,0);
    const result={status:'passed',checks:['65536vertex indexed nonplanar observed-surface mesh','orbit/pan/zoom independently changes camera','25/50/75/99 seek advances geometry and sourcePTS','camera retained across time changes','one GPU geometry and at most2decoded chunks','illustrated texture plays with geometry','wireframe inspection','no JS exceptions'],initial,samples};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='mhr') {
    await until('typeof app!=="undefined"&&app?.ready===true');await evaluate('app.controls.enableDamping=false');await delay(200);
    const initial=await evaluate('({type:app.mesh.type,vertices:app.mesh.geometry.attributes.position.count,triangles:app.mesh.geometry.index.count/3,camera:app.camera.position.toArray(),drawn:app.renderer.info.render.triangles})');
    assert.equal(initial.type,'Mesh');assert.equal(initial.vertices,18439);assert.equal(initial.triangles,36874);assert.ok(initial.drawn>=36874);
    let capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mhr-front.png'),Buffer.from(capture.data,'base64'));
    const r=await evaluate('(()=>{const b=document.getElementById("stage").getBoundingClientRect();return{x:b.x+b.width*.5,y:b.y+b.height*.5}})()');
    await command('Input.dispatchMouseEvent',{type:'mousePressed',...r,button:'left',buttons:1,clickCount:1});await command('Input.dispatchMouseEvent',{type:'mouseMoved',x:r.x+80,y:r.y+15,button:'left',buttons:1});await command('Input.dispatchMouseEvent',{type:'mouseReleased',x:r.x+80,y:r.y+15,button:'left',buttons:0,clickCount:1});
    assert.notDeepEqual(await evaluate('app.camera.position.toArray()'),initial.camera);
    await evaluate('document.getElementById("profile").click()');await delay(200);capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mhr-profile.png'),Buffer.from(capture.data,'base64'));
    assert.equal(await evaluate('app.mesh.material.type'),'MeshNormalMaterial');await evaluate('document.getElementById("normal").click()');assert.equal(await evaluate('app.mesh.material.type'),'MeshBasicMaterial');await evaluate('document.getElementById("normal").click()');
    const motion=await evaluate('app.frameCount');if(motion){assert.equal(motion,75);const before=await evaluate('app.mesh.geometry.attributes.position.array.slice(0,12).join()');const camera=await evaluate('app.camera.position.toArray()');await evaluate('app.seek(2.96)');assert.notEqual(await evaluate('app.mesh.geometry.attributes.position.array.slice(0,12).join()'),before);assert.deepEqual(await evaluate('app.camera.position.toArray()'),camera);await delay(200);assert.ok(await evaluate('(()=>{const a=app.mesh.geometry.attributes.position;for(let i=0;i<a.count;i+=16){const p=new THREE.Vector3().fromBufferAttribute(a,i).project(app.camera);if(Math.abs(p.x)>.98||Math.abs(p.y)>.98||p.z>1)return false;}return true;})()'));capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mhr-motion-end.png'),Buffer.from(capture.data,'base64'));await evaluate('app.seek(2.96);document.getElementById("play").click()');await delay(600);assert.ok(await evaluate('app.time>.3&&app.time<1'));await evaluate('document.getElementById("play").click();app.seek(.96)');}
    await delay(200);capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'mhr-volume.png'),Buffer.from(capture.data,'base64'));
    assert.equal(exceptions.length,0);const result={status:'functional_checks_passed_visual_quality_requires_review',checks:['indexed anatomical mesh18439vertices/36874triangles','orbit changes camera','profile and volume material inspectable','RGB unlit experimental material','75frames motion seek/play if supplied','camera retained across pose changes','no JS exceptions'],initial,motion_frames:motion};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='continuity'||mode==='continuity-baseline') {
    const upgraded=mode==='continuity';
    await until('typeof app!=="undefined"&&app?.frame===30&&app?.video.readyState>=2&&!!app?.background'+(upgraded?'&&!!app?.ball':''));
    await evaluate('app.controls.enableDamping=false');const samples=[];
    for(const t of[0,6,7.4,9.6,11.6]){
      await evaluate(`app.seek(${t})`);await until(`app.frame===${Math.floor(t*5)}&&!app.video.seeking`);await delay(180);
      const sample=await evaluate('({time:app.video.currentTime,source:app.source,people:app.people.length,inferred:app.people.filter(p=>p.flags&64).length,ball:!!app.ball?.visible,error:app.error,flow:app.people.filter(p=>p.endNodes).length,floorVideo:app.background.material.map instanceof THREE.VideoTexture})');samples.push(sample);assert.equal(sample.error,null);assert.equal(sample.floorVideo,false);assert.equal(sample.flow,upgraded?sample.people:0);if(t===6&&upgraded)assert.equal(sample.ball,true);if(t===0||t===9.6||t===11.6)assert.equal(sample.ball,false);
      const capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,`continuity-${t}.png`),Buffer.from(capture.data,'base64'));
    }
    await evaluate('app.seek(6);app.reset("side")');await until('app.frame===30&&!app.video.seeking');await delay(150);let capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'continuity-side.png'),Buffer.from(capture.data,'base64'));
    const camera=await evaluate('app.camera.position.toArray()');await evaluate('app.seek(7)');await until('app.frame===35&&!app.video.seeking');assert.deepEqual(await evaluate('app.camera.position.toArray()'),camera);
    const deform=await evaluate('app.people.some(p=>{if(!p.endNodes)return false;const delta=p.endNodes.map((v,k)=>v.map((x,j)=>x-p.nodes[k][j]));return delta.some(v=>v.some((x,j)=>Math.abs(x-delta[0][j])>.002));})');assert.equal(deform,upgraded);
    await evaluate('app.video.muted=true;app.video.play()');await delay(1200);assert.ok(await evaluate('app.video.currentTime>7.6&&app.frame>37'));await evaluate('app.pause()');assert.equal(exceptions.length,0);
    const result={status:'functional_pass_visual_review_required',mode,checks:upgraded?['12s/60pairedsourceframes','UPMESH02flowdeformation','ball visible at verified seed, absent at boot-drift timestamp','static photo floor','camera independent of pose/seek','nonrigid node displacement','playback advances','no JS exceptions']:['12s paired baseline RGB','original UPMESH01 surfaces, no added flow','no added ball marker','static photo floor','camera independent of seek','playback advances','no JS exceptions'],samples};await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='standing') {
    await until('typeof app!=="undefined"&&app?.frame===1050&&app?.video.readyState>=2&&!!app?.background');
    await evaluate('app.controls.enableDamping=false');const samples=[];
    for(const t of [210,450,780,899]){
      await evaluate(`app.seek(${t})`);await until(`app.frame===${Math.min(4499,Math.floor(t*5))}&&!app.video.seeking`);await delay(200);
      const sample=await evaluate('({time:app.video.currentTime,source:app.source,frame:app.frame,people:app.people.length,triangles:app.renderer.info.render.triangles,cache:app.cache.size,error:app.error,floorIsVideo:app.background.material.map instanceof THREE.VideoTexture,types:app.meshes.filter(m=>m.visible).map(m=>m.type)})');
      assert.equal(sample.error,null);assert.equal(sample.floorIsVideo,false);assert.ok(sample.cache<=2);assert.ok(sample.types.every(t=>t==='Mesh'));samples.push(sample);
      const capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,`standing-${t}.png`),Buffer.from(capture.data,'base64'));
    }
    await evaluate('app.seek(210);app.reset("side")');await until('app.frame===1050&&!app.video.seeking');await delay(200);
    let capture=await command('Page.captureScreenshot',{format:'png'});await writeFile(join(scratch,'standing-side.png'),Buffer.from(capture.data,'base64'));
    const pose=await evaluate('app.camera.position.toArray()');
    await evaluate('app.seek(120)');await until('app.frame===600&&!app.video.seeking');assert.deepEqual(await evaluate('app.camera.position.toArray()'),pose);
    await evaluate('app.video.muted=true;app.video.play()');await delay(1500);assert.ok(await evaluate('app.video.currentTime>120.5&&app.frame>602'));await evaluate('app.pause()');
    assert.equal(exceptions.length,0);const result={status:'functional_checks_passed_visual_quality_requires_review',checks:['900s movie/4500geometry samples','seek210/450/780/899','observed silhouette Mesh primitives','floor material uses staticphoto, not current RGB','at most2chunks','camera retained after seek','playback advances geometry','no JS exceptions'],samples};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='tactics') {
    await until('typeof app!=="undefined" && app?.data?.frames?.length===1800');
    await until('document.querySelector("video").readyState>=2');
    assert.ok(await evaluate('Math.abs(app.video.duration-900)<.129'));
    await evaluate('app.controls.enableDamping=false;app.video.pause();app.video.currentTime=450');
    await until('!app.video.seeking && Math.abs(app.video.currentTime-450)<.1 && app.frame===app.frameAt(450)');
    const counts=await evaluate('({top:app.topPeople.length,three:app.renderedPeople.length,triangles:app.renderer.info.render.triangles,groups:app.scene.children.filter(x=>x.type==="Group"&&x.visible).length})');
    assert.ok(counts.top>=4&&counts.top===counts.three&&counts.groups===counts.top&&counts.triangles>100);
    const start=await evaluate('app.camera.position.toArray()');
    const rect=await evaluate('(()=>{const r=document.getElementById("stage").getBoundingClientRect();return {x:r.x+r.width*.4,y:r.y+r.height*.45}})()');
    await command('Input.dispatchMouseEvent',{type:'mousePressed',x:rect.x,y:rect.y,button:'left',buttons:1,clickCount:1});
    await command('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x+100,y:rect.y+30,button:'left',buttons:1});
    await command('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x+100,y:rect.y+30,button:'left',buttons:0,clickCount:1});
    const rotated=await evaluate('app.camera.position.toArray()');assert.notDeepEqual(rotated,start);
    const checks=[];
    for(const t of [120,450,780,899]) {
      await evaluate(`app.video.currentTime=${t}`);
      await until(`!app.video.seeking && Math.abs(app.video.currentTime-${t})<.1 && app.frame===app.frameAt(${t})`);
      await delay(120);
      const value=await evaluate('({time:app.video.currentTime,source:app.source,frame:app.frame,top:app.topPeople.map(p=>[p.id,p.x,p.y]),three:app.renderedPeople.map(p=>[p.id,p.x,p.y]),camera:app.camera.position.toArray(),coverage:document.getElementById("coverage").textContent})');
      assert.deepEqual(value.top,value.three);assert.ok(Math.abs(value.source-(900+t))<1);
      assert.ok(value.camera.every((v,i)=>Math.abs(v-rotated[i])<1e-8));checks.push(value);
    }
    await evaluate('app.video.currentTime=450');await until('!app.video.seeking');
    const before=await evaluate('app.source');await evaluate('app.video.muted=true;app.video.play()');await delay(1400);
    assert.ok((await evaluate('app.source'))>before+1);await evaluate('app.video.pause()');
    assert.equal(exceptions.length,0);
    await evaluate('app.video.currentTime=CONFIG.initial_time;app.view("oblique")');
    await until('!app.video.seeking && Math.abs(app.video.currentTime-CONFIG.initial_time)<.1 && app.frame===app.frameAt(app.video.currentTime)');
    await delay(150);
    const screenshot=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
    await writeFile(join(scratch,'tactics.png'),Buffer.from(screenshot.data,'base64'));
    const result={status:'passed',checks:['real3D triangles/player meshes','orbit changes camera','1800geometry instants/900s video','synchronized top/3D positions','seek120/450/780/899','source/presentation mapping','camera retained after seek','play advances geometry','no JS exception'],counts,samples:checks};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='report') {
    await until('document.querySelectorAll("img").length===4 && Array.from(document.images).every(i=>i.complete&&i.naturalWidth===1024)');
    const evidence=await evaluate('({title:document.title,images:Array.from(document.images).map(i=>({file:i.getAttribute("src"),width:i.naturalWidth,height:i.naturalHeight})),scripts:document.scripts.length,resources:performance.getEntriesByType("resource").map(e=>e.name)})');
    assert.equal(evidence.scripts,0);assert.equal(exceptions.length,0);
    assert.ok(evidence.resources.every(resource=>new URL(resource).origin===new URL(url).origin));
    const screenshot=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
    await writeFile(join(scratch,'report.png'),Buffer.from(screenshot.data,'base64'));
    const result={status:'passed',checks:['four native1024sample images decoded','same-origin resources','no page scripts','no JS exceptions'],...evidence};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else if(mode==='video'||mode==='pair'||mode==='full') {
    await until(`document.querySelectorAll("video").length>=${mode==='full'?1:mode==='pair'?2:3} && document.querySelector("video").readyState>=2`);
    const metadata=await evaluate('Array.from(document.querySelectorAll("video")).map(v=>({src:v.getAttribute("src"),duration:v.duration,width:v.videoWidth,height:v.videoHeight,error:v.error?.message??null}))');
    // Video is separately frame-counted at exactly900s. Copied8kHz AAC can
    // extend container duration by at most one1024-sample packet (128ms).
    if(mode==='full') assert.ok(metadata[0].duration>=900 && metadata[0].duration<=900.128,'900s video with at most one AAC packet of container padding required');
    await evaluate('(()=>{const v=document.querySelector("video");v.muted=true;return v.play().then(()=>true)})()');
    await delay(700);
    const before=await evaluate('(()=>{const v=document.querySelector("video"),q=v.getVideoPlaybackQuality();return {time:v.currentTime,frames:q.totalVideoFrames,dropped:q.droppedVideoFrames};})()');
    await delay(1500);
    const playback=await evaluate('(()=>{const v=document.querySelector("video"),q=v.getVideoPlaybackQuality();return {time:v.currentTime,frames:q.totalVideoFrames,dropped:q.droppedVideoFrames,paused:v.paused,error:v.error?.message??null};})()');
    playback.measurement={seconds:playback.time-before.time,total_frames:playback.frames-before.frames,
      dropped_frames:playback.dropped-before.dropped,presented_frames:playback.frames-before.frames-(playback.dropped-before.dropped)};
    assert.ok(playback.measurement.seconds>1.2 && playback.measurement.presented_frames>=30 && !playback.paused && !playback.error,'Software video playback below20presented frames/second');
    assert.equal(exceptions.length,0);await evaluate('document.querySelector("video").pause()');
    const seeks=[];
    if(mode==='full') {
      for(const target of [120,450,780,899]) {
        await evaluate(`document.querySelector('video').currentTime=${target}`);
        await until(`(()=>{const v=document.querySelector('video');return !v.seeking && v.readyState>=2 && Math.abs(v.currentTime-${target})<.1})()`);
        await delay(150);
        seeks.push(await evaluate('(()=>{const v=document.querySelector("video");return {time:v.currentTime,ready:v.readyState,error:v.error?.message??null}})()'));
        assert.equal(seeks.at(-1).error,null);
        const capture=await command('Page.captureScreenshot',{format:'png'});
        await writeFile(join(scratch,`seek-${target}.png`),Buffer.from(capture.data,'base64'));
      }
    }
    const screenshot=await command('Page.captureScreenshot',{format:'png'});
    await writeFile(join(scratch,'viewer.png'),Buffer.from(screenshot.data,'base64'));
    const result={status:'passed',checks:['H264 browser decode','real-time playback','at least30presented frames in1.5s after warmup','no JS exceptions',...(mode==='full'?['900s duration','mid-match and899s seek decoded']:[])],metadata,playback,seeks};
    await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  } else {
  await until('typeof app!=="undefined" && app?.frame===0');
  await evaluate('app.controls.enableDamping=false');
  const start=await evaluate('app.camera.position.toArray()');
  await command('Input.dispatchMouseEvent',{type:'mousePressed',x:400,y:350,button:'left',buttons:1,clickCount:1});
  await command('Input.dispatchMouseEvent',{type:'mouseMoved',x:650,y:450,button:'left',buttons:1});
  await command('Input.dispatchMouseEvent',{type:'mouseReleased',x:650,y:450,button:'left',buttons:0,clickCount:1});
  const rotated=await evaluate('app.camera.position.toArray()');assert.notDeepEqual(rotated,start);
  const targetBefore=await evaluate('app.controls.target.toArray()');
  await command('Input.dispatchMouseEvent',{type:'mousePressed',x:500,y:350,button:'right',buttons:2,clickCount:1});
  await command('Input.dispatchMouseEvent',{type:'mouseMoved',x:570,y:400,button:'right',buttons:2});
  await command('Input.dispatchMouseEvent',{type:'mouseReleased',x:570,y:400,button:'right',buttons:0,clickCount:1});
  assert.notDeepEqual(await evaluate('app.controls.target.toArray()'),targetBefore);
  const beforeZoom=await evaluate('app.camera.position.distanceTo(app.controls.target)');
  await command('Input.dispatchMouseEvent',{type:'mouseWheel',x:500,y:350,deltaX:0,deltaY:-150});await delay(100);
  assert.notEqual(await evaluate('app.camera.position.distanceTo(app.controls.target)'),beforeZoom);
  const pose=await evaluate('app.camera.position.toArray()');
  await evaluate('document.getElementById("time").value=7;document.getElementById("time").dispatchEvent(new Event("input"))');
  await until('app.frame===7');
  const retained=await evaluate('app.camera.position.toArray()');
  assert.ok(retained.every((value,index)=>Math.abs(value-pose[index])<1e-10),'Camera pose changed across frames');
  await evaluate('document.getElementById("play").click()');await until('app.frame!==7');
  await evaluate('app.stop()');await until('!app.loading');
  await evaluate('document.getElementById("size").value=6;document.getElementById("size").dispatchEvent(new Event("input"))');
  assert.equal(await evaluate('app.cloud.material.size'),await evaluate('6*document.getElementById("stage").clientWidth/432'));
  await evaluate('document.getElementById("size").value=4;document.getElementById("size").dispatchEvent(new Event("input"))');
  const counts=[];
  for(let i=0;i<8;i++){await evaluate(`app.load(${i})`);await until(`app.frame===${i}`);counts.push(await evaluate('app.cloud.geometry.attributes.position.count'));}
  await evaluate('app.load(0)');await until('app.frame===0');await evaluate('document.getElementById("reset").click()');
  assert.ok((await evaluate('app.camera.position.length()'))<1e-8);await delay(200);
  const render=await evaluate(`(()=>{const gl=app.renderer.getContext(),ext=gl.getExtension('WEBGL_debug_renderer_info');return {
    geometries:app.renderer.info.memory.geometries,renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'unavailable',
    points:app.renderer.info.render.points,status:document.getElementById('status').textContent};})()`);
  assert.equal(render.geometries,1);assert.equal(exceptions.length,0);
  const screenshot=await command('Page.captureScreenshot',{format:'png'});
  await writeFile(join(scratch,'viewer.png'),Buffer.from(screenshot.data,'base64'));
  const result={status:'passed',checks:['real WebGL','orbit drag','pan drag','wheel zoom','pose retained across time',
    'playback','point size','all eight frames','reset','one resident geometry','no JS exceptions'],counts,render};
  await writeFile(join(scratch,'browser-results.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
  }
} finally {
  if(ws)ws.close();chrome.kill('SIGTERM');await writeFile(join(scratch,'browser.log'),logs);
}
