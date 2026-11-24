let app;
async function init(){
  const stage=document.getElementById('stage'),renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));stage.prepend(renderer.domElement);
  const scene=new THREE.Scene();scene.background=new THREE.Color('#17221b');const camera=new THREE.PerspectiveCamera(42,1,.01,100),controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=.3;controls.maxDistance=12;controls.maxPolarAngle=Math.PI*.49;
  const center=new THREE.Vector3(CONFIG.center[0],CONFIG.center[2],-CONFIG.center[1]),source=new THREE.Vector3(CONFIG.camera[0],CONFIG.camera[2],-CONFIG.camera[1]),direction=source.sub(center).normalize();
  const r=await fetch('body.bin',{credentials:'same-origin'});if(!r.ok)throw Error('No se pudo cargar el cuerpo');const data=await r.arrayBuffer();
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');if(hash!==CONFIG.sha256||data.byteLength!==CONFIG.bytes)throw Error('El cuerpo no coincide con el manifiesto');
  const d=new DataView(data),u=new Uint8Array(data);if(String.fromCharCode(...u.slice(0,8))!=='MHRFIT01'||d.getUint32(8,true)!==CONFIG.n||d.getUint32(12,true)!==CONFIG.indices)throw Error('Formato del cuerpo incorrecto');
  const positions=new Float32Array(CONFIG.n*3),colors=new Float32Array(CONFIG.n*3);let p=24;
  for(let i=0;i<CONFIG.n;i++){positions.set([d.getFloat32(p,true),d.getFloat32(p+8,true),-d.getFloat32(p+4,true)],i*3);p+=12;}
  for(let i=0;i<CONFIG.n*3;i++)colors[i]=u[p++]/255;
  const indices=new Uint16Array(data.slice(p));if(indices.length!==CONFIG.indices)throw Error('Índices incompletos');
  const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(positions,3));geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));geometry.setIndex(new THREE.BufferAttribute(indices,1));geometry.computeVertexNormals();
  const frames=[];let playing=false,time=.96,last=performance.now(),current=-1;
  if(CONFIG.motion){
    for(const chunk of CONFIG.motion.chunks){
      const response=await fetch(chunk.file,{credentials:'same-origin'});if(!response.ok)throw Error('Falta una parte del movimiento');const raw=await response.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),v=>v.toString(16).padStart(2,'0')).join('');
      if(raw.byteLength!==chunk.bytes||h!==chunk.sha256)throw Error('El movimiento no coincide con el manifiesto');
      const view=new DataView(raw),magic=String.fromCharCode(...new Uint8Array(raw,0,8)),count=view.getUint32(8,true),n=view.getUint32(12,true),start=view.getUint32(16,true);
      if(magic!=='MHRANM01'||count!==25||n!==CONFIG.n||start!==frames.length||view.getFloat64(20,true)!==25||raw.byteLength!==28+count*(8+n*12))throw Error('Formato del movimiento');
      let offset=28;
      for(let f=0;f<count;f++){offset+=8;const xyz=new Float32Array(n*3);for(let i=0;i<n;i++){const x=view.getFloat32(offset,true),y=view.getFloat32(offset+4,true),z=view.getFloat32(offset+8,true);if(![x,y,z].every(Number.isFinite))throw Error('Posición no finita');xyz.set([x,z,-y],i*3);offset+=12;}frames.push(xyz);}
    }
    document.getElementById('motion-measurements').textContent='75 cuadros interpolados a partir de tres poses; escala y forma constantes. No son 75 observaciones independientes. El apoyo se estima levantando el vértice más bajo: todavía no valida el contacto plantar.';
  }
  const observed=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide}),normal=new THREE.MeshNormalMaterial({side:THREE.DoubleSide});const mesh=new THREE.Mesh(geometry,normal);scene.add(mesh);
  scene.add(new THREE.HemisphereLight(0xf0f3df,0x33452f,.85));const light=new THREE.DirectionalLight(0xffffff,.7);light.position.copy(center).add(new THREE.Vector3(2,4,3));scene.add(light);
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(12,12),new THREE.MeshBasicMaterial({color:0x2b3b2d}));floor.rotation.x=-Math.PI/2;floor.position.set(center.x,0,center.z);scene.add(floor);const grid=new THREE.GridHelper(12,24,0x7a8b70,0x41513f);grid.position.copy(floor.position);grid.position.y=.001;scene.add(grid);
  function reset(angle=0){const v=direction.clone().applyAxisAngle(new THREE.Vector3(0,1,0),angle);v.y=Math.max(.15,v.y);v.normalize();camera.position.copy(center).addScaledVector(v,(CONFIG.framing_span||CONFIG.height)*2.2);controls.target.copy(center);controls.update();}
  document.getElementById('reset').onclick=()=>reset();document.getElementById('profile').onclick=()=>reset(Math.PI/2);document.getElementById('back').onclick=()=>reset(Math.PI);
  document.getElementById('normal').onclick=()=>{mesh.material=mesh.material===normal?observed:normal;document.getElementById('normal').textContent=mesh.material===normal?'RGB experimental':'Ver volumen';};document.getElementById('wire').onclick=()=>{mesh.material.wireframe=!mesh.material.wireframe;};
  function seek(value){time=Math.max(0,Math.min(2.999999,value));const frame=Math.min(frames.length-1,Math.round(time*25));if(frame>=0&&frame!==current){geometry.attributes.position.array.set(frames[frame]);geometry.attributes.position.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingSphere();current=frame;}document.getElementById('time').value=time;document.getElementById('clock').textContent=time.toFixed(2)+' s';}
  document.getElementById('time').oninput=e=>seek(Number(e.target.value));document.getElementById('play').onclick=()=>{playing=!playing;document.getElementById('play').textContent=playing?'Pausar':'Reproducir';};seek(time);
  function resize(){renderer.setSize(stage.clientWidth,stage.clientHeight,false);camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();}
  new ResizeObserver(resize).observe(stage);resize();reset();const m=CONFIG.metrics;
  document.getElementById('status').textContent=CONFIG.n.toLocaleString('es-AR')+' vértices · '+(CONFIG.indices/3).toLocaleString('es-AR')+' triángulos · volumen anatómico inferido';
  document.getElementById('measurements').textContent='Ajuste a '+m.visible_joint_count+' articulaciones observadas: error RMS '+(100*m.joint_rms_fraction).toFixed(1)+'% de la altura del recorte. Coincidencia con la máscara: '+(100*m.model_silhouette_iou).toFixed(1)+'%. Estos acuerdos con predicciones no prueban exactitud física.';
  function animate(){const now=performance.now();if(playing&&frames.length)seek((time+Math.min(.1,(now-last)/1000))%3);last=now;controls.update();renderer.render(scene,camera);requestAnimationFrame(animate);}animate();return{renderer,scene,camera,controls,mesh,reset,seek,get time(){return time;},get frameCount(){return frames.length;},ready:true};
}
init().then(value=>app=value).catch(e=>document.getElementById('status').textContent='Error: '+e.message);
