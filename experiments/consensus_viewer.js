/* Visualization only. Coordinates and consensus come from the Rust engine. */
let app;
function decodeFrame(buffer, expected) {
  if (buffer.byteLength !== expected.bytes || buffer.byteLength < 28) throw Error('Tamaño de cuadro incorrecto');
  const view = new DataView(buffer), bytes = new Uint8Array(buffer);
  if (String.fromCharCode(...bytes.slice(0,8)) !== 'PCFRAME1') throw Error('Formato de cuadro incorrecto');
  const n = view.getUint32(8,true), time = view.getFloat64(12,true), ref = view.getFloat64(20,true);
  if (n !== expected.n || n > 65536 || buffer.byteLength !== 28+n*16 || time !== expected.time || ref !== CONFIG.reference)
    throw Error('Cabecera de cuadro incorrecta');
  const positions = new Float32Array(n*3), colors = new Float32Array(n*3);
  for (let i=0;i<n;i++) {
    const offset=28+i*16;
    for (let k=0;k<3;k++) {
      const value=view.getFloat32(offset+k*4,true);
      if (!Number.isFinite(value)) throw Error('Coordenadas no finitas');
      positions[3*i+k]=(k===0?1:-1)*value/ref;
      colors[3*i+k]=bytes[offset+12+k]/255;
    }
    if(bytes[offset+15]>=9) throw Error('Vista de origen incorrecta');
  }
  return {positions, colors, n, time};
}
function init() {
  const stage=document.getElementById('stage'), status=document.getElementById('status');
  const renderer=new THREE.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2)); stage.prepend(renderer.domElement);
  const scene=new THREE.Scene(); scene.background=new THREE.Color('#141d19');
  const camera=new THREE.PerspectiveCamera(80,1,.001,1000);
  const b=CONFIG.basis_columns;
  camera.up.set(-b[1][0],b[1][1],b[1][2]);
  const controls=new THREE.OrbitControls(camera,renderer.domElement);
  controls.enableDamping=true; controls.minDistance=.02; controls.maxDistance=30;
  const material=new THREE.PointsMaterial({size:4,sizeAttenuation:false,vertexColors:true});
  let pointSize=4;
  const state={renderer,scene,camera,controls,frame:-1,cloud:null,request:0,timer:null,loading:false,decoded:null};
  function reset() {
    camera.position.set(0,0,0);
    controls.target.set(b[2][0],-b[2][1],-b[2][2]);
    controls.update();
  }
  function resize() {
    renderer.setSize(stage.clientWidth,stage.clientHeight,false);
    camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();
    material.size=pointSize*stage.clientWidth/432;
  }
  async function load(index) {
    const request=++state.request, expected=CONFIG.frames[index];state.loading=true;
    status.textContent='Cargando cuadro…';
    try {
      const response=await fetch(expected.file,{credentials:'same-origin'});
      if(!response.ok) throw Error('No se pudo cargar el cuadro ('+response.status+')');
      const buffer=await response.arrayBuffer();
      if(request!==state.request) return;
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),b=>b.toString(16).padStart(2,'0')).join('');
      if(hash!==expected.sha256) throw Error('El hash del cuadro no coincide');
      if(request!==state.request) return;
      const decoded=decodeFrame(buffer,expected);
      const geometry=new THREE.BufferGeometry();
      geometry.setAttribute('position',new THREE.BufferAttribute(decoded.positions,3));
      geometry.setAttribute('color',new THREE.BufferAttribute(decoded.colors,3));
      if(state.cloud) {scene.remove(state.cloud);state.cloud.geometry.dispose();}
      state.cloud=new THREE.Points(geometry,material);scene.add(state.cloud);
      state.decoded=decoded;state.frame=index;
      document.getElementById('time').value=index;
      document.getElementById('clock').textContent=expected.time+' s';
      status.textContent=decoded.n.toLocaleString('es-AR')+' puntos · superficies observadas';
    } catch(error) {
      if(request===state.request) {status.textContent='Error: '+error.message;stop();}
    } finally {if(request===state.request) state.loading=false;}
  }
  function stop() {
    clearInterval(state.timer);state.timer=null;
    document.getElementById('play').textContent='Reproducir';document.getElementById('play').setAttribute('aria-pressed','false');
  }
  document.getElementById('reset').onclick=reset;
  document.getElementById('time').oninput=event=>{stop();load(+event.target.value);};
  document.getElementById('size').oninput=event=>{pointSize=+event.target.value;material.size=pointSize*stage.clientWidth/432;};
  document.getElementById('play').onclick=()=>{
    if(state.timer) return stop();
    state.timer=setInterval(()=>{if(!state.loading)load((state.frame+1)%CONFIG.frames.length);},500);
    document.getElementById('play').textContent='Pausa';document.getElementById('play').setAttribute('aria-pressed','true');
  };
  document.getElementById('timing').textContent='Con nueve vistas y dos cuadros 3D por segundo: unas '+
    CONFIG.timing.ten_minutes_at_2fps_hours.toFixed(1).replace('.',',')+' horas en CPU; a un cuadro por segundo, '+
    CONFIG.timing.ten_minutes_at_1fps_hours.toFixed(1).replace('.',',')+' horas. GPU todavía sin medir.';
  new ResizeObserver(resize).observe(stage);resize();reset();load(0);
  function animate(){controls.update();renderer.render(scene,camera);requestAnimationFrame(animate);}animate();
  return Object.assign(state,{load,reset,stop});
}
try {app=init();} catch(error) {document.getElementById('status').textContent='No se pudo iniciar WebGL: '+error.message;}
