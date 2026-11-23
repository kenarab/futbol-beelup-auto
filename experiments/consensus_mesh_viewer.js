/* Presentation only: indexed observed surfaces are exported by Rust. */
let app;
function decodeMesh(buffer,expected){
  const d=new DataView(buffer),u=new Uint8Array(buffer);
  if(buffer.byteLength!==expected.bytes||String.fromCharCode(...u.slice(0,8))!=='MSHSEQ01'||d.getUint32(8,true)!==4||d.getUint32(12,true)!==65536||d.getUint32(16,true)!==256)throw Error('Formato de malla incorrecto');
  let p=100;const frames=[];
  for(let j=0;j<4;j++){
    const pts=d.getFloat64(p,true),n=d.getUint32(p+8,true);p+=12;
    if(!Number.isFinite(pts)||!n||n%3||n>390150)throw Error('Cabecera de cuadro incorrecta');
    const positions=new Float32Array(buffer.slice(p,p+65536*12));p+=65536*12;
    const indices=new Uint16Array(buffer.slice(p,p+n*2));p+=n*2;
    if(positions.length!==65536*3||indices.length!==n||positions.some(v=>!Number.isFinite(v)))throw Error('Malla incompleta');
    frames.push({pts,positions,indices});
  }
  if(p!==buffer.byteLength)throw Error('Longitud de malla incorrecta');return frames;
}
function init(){
  const stage=document.getElementById('stage'),status=document.getElementById('status'),video=document.getElementById('texture');
  const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));stage.prepend(renderer.domElement);
  const scene=new THREE.Scene();scene.background=new THREE.Color('#141d19');
  const camera=new THREE.PerspectiveCamera(80,1,.001,1000),b=CONFIG.basis;
  camera.up.set(-b[1][0],b[1][1],b[1][2]);
  const controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=.03;controls.maxDistance=8;
  const texture=new THREE.VideoTexture(video);texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=false;
  const material=new THREE.MeshBasicMaterial({map:texture,side:THREE.DoubleSide});
  const geometry=new THREE.BufferGeometry(),uv=new Float32Array(CONFIG.n*2);
  for(let i=0;i<CONFIG.n;i++){uv[2*i]=(2*(i%256)+.5)/512;uv[2*i+1]=1-(2*Math.floor(i/256)+.5)/512;}
  geometry.setAttribute('uv',new THREE.BufferAttribute(uv,2));
  geometry.setAttribute('position',new THREE.BufferAttribute(new Float32Array(CONFIG.n*3),3).setUsage(THREE.DynamicDrawUsage));
  geometry.setIndex(new THREE.BufferAttribute(new Uint16Array(390150),1).setUsage(THREE.DynamicDrawUsage));
  geometry.setDrawRange(0,0);
  const mesh=new THREE.Mesh(geometry,material);mesh.frustumCulled=false;scene.add(mesh);
  const cache=new Map(),pending=new Map();let request=0;
  const state={scene,renderer,camera,controls,mesh,video,frame:-1,loading:false,cache,source:null,error:null};
  function reset(side=false){
    const x=side ? .18 : 0,y=-.10,z=-.08;
    camera.position.set(x*b[0][0]+y*b[1][0]+z*b[2][0],-x*b[0][1]-y*b[1][1]-z*b[2][1],-x*b[0][2]-y*b[1][2]-z*b[2][2]);
    controls.target.set(b[2][0],-b[2][1],-b[2][2]);controls.update();
  }
  function fail(e){state.error=e.message;video.pause();status.textContent='Error: '+e.message;}
  async function chunk(index){
    if(cache.has(index))return cache.get(index);if(pending.has(index))return pending.get(index);
    const job=(async()=>{
      const expected=CONFIG.chunks[index],r=await fetch(expected.file,{credentials:'same-origin'});
      if(!r.ok)throw Error('No se pudo cargar la malla ('+r.status+')');
      const data=await r.arrayBuffer(),hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');
      if(hash!==expected.sha256)throw Error('El hash de la malla no coincide');
      const decoded=decodeMesh(data,expected);
      for(let j=0;j<4;j++)if(decoded[j].pts!==CONFIG.frames[4*index+j].pts||decoded[j].indices.length!==CONFIG.frames[4*index+j].triangles*3)throw Error('Tiempos o caras incorrectos');
      cache.set(index,decoded);
      while(cache.size>2){const keep=Math.floor(Math.max(state.frame,0)/4),key=Array.from(cache.keys()).find(k=>k!==keep&&k!==index);cache.delete(key??cache.keys().next().value);}
      return decoded;
    })();pending.set(index,job);
    try{return await job;}finally{pending.delete(index);}
  }
  async function load(index){
    index=Math.max(0,Math.min(99,index));const ticket=++request;state.loading=true;
    try{
      const frames=await chunk(Math.floor(index/4));if(ticket!==request)return;
      const data=frames[index%4];
      geometry.attributes.position.array.set(data.positions);geometry.attributes.position.needsUpdate=true;
      geometry.index.array.set(data.indices);geometry.index.needsUpdate=true;geometry.setDrawRange(0,data.indices.length);
      state.frame=index;state.source=data.pts;
      document.getElementById('time').value=index;
      document.getElementById('clock').textContent=(index/25).toFixed(2)+' s · PTS '+data.pts.toFixed(3);
      status.textContent=(data.indices.length/3).toLocaleString('es-AR')+' triángulos · superficies observadas · cámara libre';
      const next=Math.floor(index/4)+1;
      if(next<25&&!pending.has(next)&&!cache.has(next))chunk(next).catch(fail);
    }catch(e){fail(e);}finally{if(ticket===request)state.loading=false;}
  }
  function pause(){video.pause();}
  async function seek(index){pause();video.currentTime=index/25;await load(index);}
  document.getElementById('reset').onclick=()=>reset();document.getElementById('side').onclick=()=>reset(true);
  document.getElementById('wire').onchange=e=>{material.wireframe=e.target.checked;material.map=e.target.checked?null:texture;material.needsUpdate=true;};
  document.getElementById('time').oninput=e=>seek(+e.target.value);
  document.getElementById('play').onclick=()=>{if(video.paused){if(video.ended)video.currentTime=0;video.play().catch(fail);}else pause();};
  video.onplay=()=>{document.getElementById('play').textContent='Pausa';};video.onpause=()=>{document.getElementById('play').textContent='Reproducir';};
  function resize(){renderer.setSize(stage.clientWidth,stage.clientHeight,false);camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();}
  new ResizeObserver(resize).observe(stage);resize();reset();load(0);
  function animate(){
    const frame=Math.min(99,Math.floor(video.currentTime*25+1e-5));
    if(!state.error&&!state.loading&&frame!==state.frame)load(frame);
    controls.update();renderer.render(scene,camera);requestAnimationFrame(animate);
  }animate();return Object.assign(state,{load,seek,reset,pause});
}
try{app=init();}catch(e){document.getElementById('status').textContent='No se pudo iniciar WebGL: '+e.message;}
