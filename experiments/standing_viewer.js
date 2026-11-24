/* Presentation of engine-exported connected surface patches; no team/pose inference. */
let app;
const CW=64,CH=128,COLS=65,ROWS=129,VERTS=COLS*ROWS;
function decodePeople(buffer,expected){
  if(buffer.byteLength!==expected.bytes)throw Error('Tamaño de datos incorrecto');
  const d=new DataView(buffer),u=new Uint8Array(buffer);
  const count=expected.frames??150;
  const magic=String.fromCharCode(...u.slice(0,8));if(!['UPMESH01','UPMESH02'].includes(magic)||d.getUint32(8,true)!==count||d.getUint32(16,true)!==64||d.getUint32(20,true)!==128||d.getUint32(24,true)!==5||d.getUint32(28,true)!==9)throw Error('Formato de siluetas incorrecto');
  let p=32;const frames=[];
  for(let j=0;j<count;j++){
    const sourceIndex=d.getUint32(p,true),pts=d.getFloat64(p+4,true),time=d.getFloat64(p+12,true),n=d.getUint32(p+20,true);p+=24;
    if(n>28||!Number.isFinite(pts)||!Number.isFinite(time))throw Error('Cuadro de siluetas incorrecto');
    const people=[];
    for(let k=0;k<n;k++){
      const id=d.getUint32(p,true),score=d.getFloat32(p+4,true),height=d.getFloat32(p+8,true),foot=[12,16,20].map(o=>d.getFloat32(p+o,true)),flags=d.getUint32(p+24,true);p+=44;
      const nodes=[];
      for(let i=0;i<45;i++){nodes.push([d.getFloat32(p,true),d.getFloat32(p+4,true),d.getFloat32(p+8,true),d.getUint16(p+12,true)/65535,d.getUint16(p+14,true)/65535]);p+=16;}
      const mask=u.slice(p,p+1024);p+=1024;
      const normal=[0,4,8].map(o=>d.getFloat32(p+o,true)),thickness=d.getFloat32(p+12,true);p+=16;
      if(!nodes.flat().every(Number.isFinite)||!foot.every(Number.isFinite)||!height||!Number.isFinite(thickness))throw Error('Superficie no finita');
      let endNodes=null;if(magic==='UPMESH02'){endNodes=[];for(let k=0;k<45;k++){endNodes.push([d.getFloat32(p,true),d.getFloat32(p+4,true),d.getFloat32(p+8,true)]);p+=12;}if(!endNodes.flat().every(Number.isFinite))throw Error('Movimiento no finito');}
      people.push({id,score,height,foot,flags,nodes,mask,normal,thickness,endNodes});
    }
    frames.push({sourceIndex,pts,time:CONFIG.retime_to_samples?(d.getUint32(12,true)+j)/5:time,people});
  }
  if(p!==buffer.byteLength)throw Error('Longitud de siluetas incorrecta');return frames;
}
function dense(body){
  const positions=new Float32Array(VERTS*6),uv=new Float32Array(VERTS*4);
  for(let y=0;y<ROWS;y++)for(let x=0;x<COLS;x++){
    const xx=x/CW*4,yy=y/CH*8,ix=Math.min(3,Math.floor(xx)),iy=Math.min(7,Math.floor(yy)),a=xx-ix,b=yy-iy;
    const keys=[iy*5+ix,iy*5+ix+1,(iy+1)*5+ix,(iy+1)*5+ix+1],weights=[(1-a)*(1-b),a*(1-b),(1-a)*b,a*b],v=[0,0,0,0,0];
    for(let j=0;j<4;j++)for(let k=0;k<5;k++)v[k]+=body.nodes[keys[j]][k]*weights[j];
    const i=y*COLS+x;
    for(let layer=0;layer<2;layer++){
      const offset=layer*body.thickness,world=[v[0]+body.normal[0]*offset,v[1]+body.normal[1]*offset,Math.max(.02,v[2])];
      positions.set([world[0],world[2],-world[1]],(i+layer*VERTS)*3);uv.set([v[3],v[4]],(i+layer*VERTS)*2);
    }
  }
  return {positions,uv};
}
function topology(mask){
  const out=[],on=(x,y)=>x>=0&&y>=0&&x<CW&&y<CH&&((mask[(y*CW+x)>>3]>>((y*CW+x)&7))&1);
  const side=(a,b)=>out.push(a,b,b+VERTS,a,b+VERTS,a+VERTS);
  for(let y=0;y<CH;y++)for(let x=0;x<CW;x++)if(on(x,y)){
    const a=y*COLS+x,b=a+1,c=a+COLS,d=c+1;
    out.push(a,b,c,b,d,c,a+VERTS,c+VERTS,b+VERTS,b+VERTS,c+VERTS,d+VERTS);
    if(!on(x,y-1))side(a,b);if(!on(x+1,y))side(b,d);if(!on(x,y+1))side(d,c);if(!on(x-1,y))side(c,a);
  }
  return new Uint16Array(out);
}
function init(){
  const stage=document.getElementById('stage'),status=document.getElementById('status'),video=document.getElementById('source');
  const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));stage.prepend(renderer.domElement);
  const scene=new THREE.Scene();scene.background=new THREE.Color('#18221c');
  const camera=new THREE.PerspectiveCamera(70,1,.03,500),controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=.5;controls.maxDistance=70;controls.maxPolarAngle=Math.PI*.495;
  const texture=new THREE.VideoTexture(video);texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=false;
  const material=new THREE.ShaderMaterial({uniforms:{map:{value:texture},blend:{value:0}},side:THREE.DoubleSide,
    vertexShader:'attribute vec3 nextPosition;attribute float backSide;uniform float blend;varying vec2 vUv;varying float vBack;void main(){vUv=uv;vBack=backSide;gl_Position=projectionMatrix*modelViewMatrix*vec4(mix(position,nextPosition,blend),1.);}',
    fragmentShader:'precision mediump float;uniform sampler2D map;varying vec2 vUv;varying float vBack;void main(){vec3 c=texture2D(map,vUv).rgb;vec3 a=texture2D(map,vUv+vec2(.0015,0.)).rgb;vec3 b=texture2D(map,vUv+vec2(0.,.0015)).rgb;float edge=smoothstep(.10,.32,max(length(c-a),length(c-b)));c=floor(c*7.+.5)/7.;c*=1.-.65*edge;c=mix(c,vec3(.18,.23,.18),smoothstep(.05,.95,vBack));gl_FragColor=vec4(c,1.);}' });
  const pool=[],cache=new Map(),pending=new Map();let req=0;
  const state={renderer,scene,camera,controls,video,cache,frame:-1,source:null,people:[],meshes:pool,loading:false,error:null,pair:null,presentedTime:null};
  let ballFrames=null,ballSprite=null;
  async function ball(){const response=await fetch('ball.bin',{credentials:'same-origin'});if(!response.ok)throw Error('No se pudo cargar la pelota');const data=await response.arrayBuffer(),d=new DataView(data),u=new Uint8Array(data),n=d.getUint32(8,true);if(String.fromCharCode(...u.slice(0,8))!=='BALLRAY1'||n!==CONFIG.samples||data.byteLength!==12+n*44)throw Error('Formato pelota');ballFrames=[];for(let i=0;i<n;i++){const p=12+i*44,xyz=[20,24,28].map(o=>d.getFloat32(p+o,true)),tag=d.getUint32(p+40,true);if(!xyz.every(Number.isFinite)||tag>2)throw Error('Pelota no finita');ballFrames.push({xyz,tag});}
    const canvas=document.createElement('canvas');canvas.width=canvas.height=64;const c=canvas.getContext('2d');c.beginPath();c.arc(32,32,24,0,Math.PI*2);c.fillStyle='#faf8e9';c.fill();c.strokeStyle='#20281f';c.lineWidth=5;c.stroke();ballSprite=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(canvas),depthTest:false,depthWrite:false}));ballSprite.scale.set(.38,.38,1);ballSprite.visible=false;ballSprite.renderOrder=10;scene.add(ballSprite);state.ball=ballSprite;}
  function presented(now,metadata){state.presentedTime=metadata.mediaTime;video.requestVideoFrameCallback(presented);}
  if(video.requestVideoFrameCallback)video.requestVideoFrameCallback(presented);
  function reset(kind='source'){
    const g=CONFIG.goals,c=CONFIG.camera;
    if(kind==='top'){camera.position.set(g.L/2,33,-g.W/2);controls.target.set(g.L/2,0,-g.W/2);}
    else{camera.position.set(c[0]+(kind==='side'?3:0),c[2]+(kind==='side'?.5:0),-c[1]+(kind==='side'?1:.1));controls.target.set(g.L/2,1,-g.W/2);}
    controls.update();
  }
  function fail(e){state.error=e.message;video.pause();status.textContent='Error: '+e.message;}
  async function chunk(index){
    if(cache.has(index))return cache.get(index);if(pending.has(index))return pending.get(index);
    const job=(async()=>{const expected=CONFIG.chunks[index],r=await fetch(expected.file,{credentials:'same-origin'});if(!r.ok)throw Error('No se pudo cargar el tramo');
      const b=await r.arrayBuffer(),hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');if(hash!==expected.sha256)throw Error('Hash del tramo incorrecto');
      const decoded=decodePeople(b,expected);cache.set(index,decoded);
      while(cache.size>2){const keep=Math.floor(Math.max(state.frame,0)/CONFIG.frames_per_chunk),key=Array.from(cache.keys()).find(k=>k!==keep&&k!==index);cache.delete(key??cache.keys().next().value);}return decoded;
    })();pending.set(index,job);try{return await job;}finally{pending.delete(index);}
  }
  function allocate(){
    const geometry=new THREE.BufferGeometry();for(const n of ['position','nextPosition'])geometry.setAttribute(n,new THREE.BufferAttribute(new Float32Array(VERTS*6),3).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(VERTS*4),2).setUsage(THREE.DynamicDrawUsage));
    const back=new Float32Array(VERTS*2);back.fill(1,VERTS);geometry.setAttribute('backSide',new THREE.BufferAttribute(back,1));
    geometry.setIndex(new THREE.BufferAttribute(new Uint16Array(196608),1).setUsage(THREE.DynamicDrawUsage));geometry.setDrawRange(0,0);
    const mesh=new THREE.Mesh(geometry,material);mesh.frustumCulled=false;scene.add(mesh);pool.push(mesh);return mesh;
  }
  function install(a,b){
    state.people=a.people;state.pair=[a,b];
    for(let i=0;i<Math.max(pool.length,a.people.length);i++){
      const mesh=pool[i]??allocate();mesh.visible=i<a.people.length;if(!mesh.visible)continue;
      const body=a.people[i],next=b.people.find(p=>p.id===body.id)??body,one=dense(body),two=dense(body.endNodes?{...body,nodes:body.endNodes.map((xyz,k)=>[...xyz,...body.nodes[k].slice(3)])}:next),g=mesh.geometry;
      for(const [name,data]of [['position',one.positions],['nextPosition',two.positions],['uv',one.uv]]){g.attributes[name].array.set(data);g.attributes[name].needsUpdate=true;}
      const indices=topology(body.mask);if(indices.length>g.index.array.length)throw Error('Malla supera límite de representación');g.index.array.set(indices);g.index.needsUpdate=true;g.setDrawRange(0,indices.length);
    }
  }
  async function load(index){
    const ticket=++req;state.loading=true;
    try{const size=CONFIG.frames_per_chunk,k=Math.floor(index/size),frames=await chunk(k),a=frames[index%size];let b=a;
      if(index<CONFIG.samples-1)b=index%size<size-1?frames[index%size+1]:(await chunk(k+1))[0];if(ticket!==req)return;
      install(a,b);state.frame=index;state.source=a.pts;
      status.textContent=a.people.length+' recortes estimados de personas'+(CONFIG.showPropagated?' · '+a.people.filter(p=>p.flags&64).length+' estimados con cuadros vecinos':'')+' · fondo separado · equipos sin validar';
      if(k+1<CONFIG.chunks.length&&!cache.has(k+1)&&!pending.has(k+1))chunk(k+1).catch(fail);
    }catch(e){fail(e);}finally{if(ticket===req)state.loading=false;}
  }
  function pause(){video.pause();}
  async function seek(t){pause();video.currentTime=Math.max(0,Math.min(CONFIG.duration-.04,t));state.presentedTime=null;await load(Math.min(CONFIG.samples-1,Math.floor(video.currentTime*5)));}
  document.getElementById('play').onclick=()=>video.paused?video.play().catch(fail):pause();
  document.getElementById('time').oninput=e=>seek(+e.target.value);document.getElementById('begin').onclick=()=>seek(0);
  document.getElementById('reset').onclick=()=>reset();document.getElementById('side').onclick=()=>reset('side');document.getElementById('top').onclick=()=>reset('top');
  document.getElementById('wire').onchange=e=>{material.wireframe=e.target.checked;};
  video.onplay=()=>document.getElementById('play').textContent='Pausa';video.onpause=()=>document.getElementById('play').textContent='Reproducir';
  const reference=document.getElementById('reference');if(reference)reference.closest('details').ontoggle=()=>{if(reference.closest('details').open)reference.currentTime=video.currentTime+(CONFIG.reference_offset??0);};
  async function bg(){const r=await fetch('background.bin',{credentials:'same-origin'});if(!r.ok)throw Error('No se pudo cargar la cancha');const b=await r.arrayBuffer(),d=new DataView(b),u=new Uint8Array(b);
    if(String.fromCharCode(...u.slice(0,8))!=='UPBG0001')throw Error('Fondo inválido');const n=d.getUint32(8,true),ni=d.getUint32(12,true);if(n>65535||b.byteLength!==16+n*20+ni*2)throw Error('Longitud del fondo');
    const pos=new Float32Array(n*3),uv=new Float32Array(n*2);for(let i=0;i<n;i++){const p=16+i*20;pos.set([d.getFloat32(p,true),d.getFloat32(p+8,true),-d.getFloat32(p+4,true)],i*3);uv.set([d.getFloat32(p+12,true),d.getFloat32(p+16,true)],i*2);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setIndex(new THREE.BufferAttribute(new Uint16Array(b.slice(16+n*20)),1));
    const map=new THREE.TextureLoader().load('background.jpg');const mesh=new THREE.Mesh(g,new THREE.MeshBasicMaterial({map,side:THREE.DoubleSide}));scene.add(mesh);state.background=mesh;
  }
  function goalLine(a,b){const aa=new THREE.Vector3(a[0],a[2],-a[1]),bb=new THREE.Vector3(b[0],b[2],-b[1]),delta=bb.clone().sub(aa);const m=new THREE.Mesh(new THREE.CylinderGeometry(.035,.035,delta.length(),8),new THREE.MeshBasicMaterial({color:0xdddcca}));m.position.copy(aa.add(bb).multiplyScalar(.5));m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),delta.normalize());scene.add(m);}
  const g=CONFIG.goals;for(const x of [0,g.L]){const lo=g.g-g.goal_w/2,hi=g.g+g.goal_w/2;goalLine([x,lo,0],[x,lo,g.goal_h]);goalLine([x,hi,0],[x,hi,g.goal_h]);goalLine([x,lo,g.goal_h],[x,hi,g.goal_h]);}
  function resize(){renderer.setSize(stage.clientWidth,stage.clientHeight,false);camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();}
  new ResizeObserver(resize).observe(stage);resize();reset();bg().catch(fail);
  if(CONFIG.hasBall)ball().catch(fail);
  video.onloadedmetadata=()=>seek(CONFIG.initial_time);if(video.readyState>=1)seek(CONFIG.initial_time);
  function animate(){
    const t=video.currentTime,index=Math.min(CONFIG.samples-1,Math.max(0,Math.round((state.presentedTime??(Math.floor(t*5)/5))*5)));if(!state.error&&!state.loading&&state.frame!==index)load(index);
    if(state.pair){const[a,b]=state.pair;material.uniforms.blend.value=b.time>a.time?Math.max(0,Math.min(1,(t-a.time)/(b.time-a.time))):0;state.source=a.pts+(b.pts-a.pts)*material.uniforms.blend.value;}
    if(ballSprite&&ballFrames){const i=Math.min(ballFrames.length-1,Math.floor(t*5)),a=ballFrames[i],b=ballFrames[Math.min(i+1,ballFrames.length-1)],alpha=Math.min(1,t*5-i);ballSprite.visible=!!a.tag;if(a.tag){const xyz=a.xyz.map((v,k)=>b.tag?v+(b.xyz[k]-v)*alpha:v);ballSprite.position.set(xyz[0],xyz[2],-xyz[1]);}const label=document.getElementById('ball-status');if(label)label.textContent=a.tag?'Pelota: seguimiento local · altura desconocida':'Pelota: sin confirmar en este instante';}
    const total=Math.floor(20*3600+15*60+t+(CONFIG.presentation_offset??0)),clock=[Math.floor(total/3600),Math.floor(total/60)%60,total%60].map(v=>String(v).padStart(2,'0')).join(':');
    document.getElementById('clock').textContent=clock+' · '+(CONFIG.duration===900?(t/60).toFixed(2)+' / 15 min':t.toFixed(1)+' / '+CONFIG.duration+' s');if(document.activeElement!==document.getElementById('time'))document.getElementById('time').value=t;
    controls.update();renderer.render(scene,camera);requestAnimationFrame(animate);
  }animate();return Object.assign(state,{load,seek,pause,reset});
}
try{app=init();}catch(e){document.getElementById('status').textContent='No se pudo iniciar WebGL: '+e.message;}
