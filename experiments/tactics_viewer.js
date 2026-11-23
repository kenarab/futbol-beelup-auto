/* Presentation only: tracking, team aggregation and spatial metrics come from Rust. */
'use strict';
let app;
function decodeTactics(buffer) {
  const d=new DataView(buffer);let offset=0;
  const u=()=>{const n=d.getUint32(offset,true);offset+=4;return n;};
  const f=()=>{const n=d.getFloat32(offset,true);offset+=4;if(!Number.isFinite(n))throw Error('Valor no finito');return n;};
  const t=()=>{const n=d.getFloat64(offset,true);offset+=8;if(!Number.isFinite(n))throw Error('Tiempo no finito');return n;};
  const magic=new TextDecoder().decode(new Uint8Array(buffer,0,8));offset=8;
  if(magic!=='TACTOUT1')throw Error('Formato de posiciones incorrecto');
  const n=u();if(n!==1800)throw Error('Falta cobertura temporal');
  const pitch=Array.from({length:5},f),frames=[];
  for(let k=0;k<n;k++) {
    const source=t(),time=t(),count=u(),complete=u();
    if(count>64||complete>1||source<900||source>=1800||time<0||time>=900||(k&&time<=frames[k-1].time))throw Error('Registro de tiempo inválido');
    const metrics=[Array.from({length:8},f),Array.from({length:8},f)],people=[];
    for(let j=0;j<count;j++) {const id=u(),team=u(),x=f(),y=f(),vx=f(),vy=f(),confidence=f(),certainty=f();
      if(team>2||x<0||x>pitch[0]||y<0||y>pitch[1])throw Error('Posición/equipo inválido');
      people.push({id,team,x,y,vx,vy,confidence,certainty});}
    frames.push({source,time,complete,metrics,people});
  }
  if(offset!==buffer.byteLength)throw Error('Bytes sobrantes');return {pitch,frames};
}
async function init() {
  const video=document.getElementById('video'),stage=document.getElementById('stage'),top=document.getElementById('top');
  video.addEventListener('loadedmetadata',()=>video.currentTime=CONFIG.initial_time,{once:true});video.src=CONFIG.video;
  const response=await fetch('tactics.bin',{credentials:'same-origin'});if(!response.ok)throw Error('No se pudieron cargar posiciones');
  const buffer=await response.arrayBuffer();if(buffer.byteLength!==CONFIG.binary.bytes)throw Error('Tamaño de posiciones incorrecto');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),b=>b.toString(16).padStart(2,'0')).join('');
  if(hash!==CONFIG.binary.sha256)throw Error('Hash de posiciones incorrecto');
  const data=decodeTactics(buffer),[L,W,g,gw,gh]=data.pitch;
  const scene=new THREE.Scene();scene.background=new THREE.Color('#e9eee2');
  const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));stage.append(renderer.domElement);
  const camera=new THREE.PerspectiveCamera(48,1,.1,200);const controls=new THREE.OrbitControls(camera,renderer.domElement);
  controls.enableDamping=true;controls.target.set(L/2,.6,W/2);controls.minDistance=5;controls.maxDistance=80;controls.maxPolarAngle=Math.PI/2-.035;
  scene.add(new THREE.HemisphereLight(0xffffff,0x62745a,1.15));
  const light=new THREE.DirectionalLight(0xffffff,.65);light.position.set(5,20,5);scene.add(light);
  const ground=new THREE.Mesh(new THREE.PlaneGeometry(L,W),new THREE.MeshLambertMaterial({color:0x647c58}));ground.rotation.x=-Math.PI/2;ground.position.set(L/2,0,W/2);scene.add(ground);
  const lineMaterial=new THREE.LineBasicMaterial({color:0xe9eddd});
  function line(points){const geometry=new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(...p)));const l=new THREE.Line(geometry,lineMaterial);scene.add(l);}
  line([[0,.015,0],[L,.015,0],[L,.015,W],[0,.015,W],[0,.015,0]]);line([[L/2,.015,0],[L/2,.015,W]]);
  line(Array.from({length:65},(_,i)=>[L/2+1.7*Math.cos(i/64*2*Math.PI),.016,W/2+1.7*Math.sin(i/64*2*Math.PI)]));
  for(const x of [0,L]) {line([[x,0,g-gw/2],[x,gh,g-gw/2],[x,gh,g+gw/2],[x,0,g+gw/2]]);const back=x===0?-.7:L+.7;line([[x,gh,g-gw/2],[back,gh,g-gw/2],[back,0,g-gw/2]]);line([[x,gh,g+gw/2],[back,gh,g+gw/2],[back,0,g+gw/2]]);line([[back,gh,g-gw/2],[back,gh,g+gw/2]]);}
  const postMaterial=new THREE.MeshLambertMaterial({color:0xe1dfd1});
  function post(a,b){a=new THREE.Vector3(...a);b=new THREE.Vector3(...b);const delta=b.clone().sub(a);const mesh=new THREE.Mesh(new THREE.CylinderGeometry(.035,.035,delta.length(),8),postMaterial);mesh.position.copy(a.clone().add(b).multiplyScalar(.5));mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),delta.normalize());scene.add(mesh);}
  for(const x of [0,L]){post([x,0,g-gw/2],[x,gh,g-gw/2]);post([x,0,g+gw/2],[x,gh,g+gw/2]);post([x,gh,g-gw/2],[x,gh,g+gw/2]);}
  const materials=[0x92998b,0xf2eee2,0x293d59].map(color=>new THREE.MeshLambertMaterial({color}));
  const headMaterial=new THREE.MeshLambertMaterial({color:0xb4ac94}),legsMaterial=new THREE.MeshLambertMaterial({color:0x3e493f});
  const torsoGeometry=new THREE.CylinderGeometry(.23,.2,.65,8),headGeometry=new THREE.SphereGeometry(.17,8,6),legGeometry=new THREE.CylinderGeometry(.065,.065,.72,6);
  const pool=[];
  function figure(){const group=new THREE.Group(),shirt=new THREE.Mesh(torsoGeometry,materials[0]);shirt.position.y=1.08;group.add(shirt);
    const head=new THREE.Mesh(headGeometry,headMaterial);head.position.y=1.61;group.add(head);
    for(const x of [-.12,.12]){const leg=new THREE.Mesh(legGeometry,legsMaterial);leg.position.set(x,.43,0);group.add(leg);}
    group.userData.shirt=shirt;scene.add(group);return group;}
  for(let i=0;i<64;i++)pool.push(figure());
  function view(mode){controls.target.set(L/2,.5,W/2);if(mode==='top')camera.position.set(L/2,30,W/2+.001);else if(mode==='source')camera.position.set(CONFIG.camera[0],CONFIG.camera[2]+3,CONFIG.camera[1]-4);else camera.position.set(L*.9,12,-W*.55);controls.update();}
  document.getElementById('oblique').onclick=()=>view('oblique');document.getElementById('overhead').onclick=()=>view('top');document.getElementById('source').onclick=()=>view('source');
  function resize(){renderer.setSize(stage.clientWidth,stage.clientHeight,false);camera.aspect=stage.clientWidth/stage.clientHeight;camera.updateProjectionMatrix();const scale=Math.min(devicePixelRatio,2);top.width=top.clientWidth*scale;top.height=top.clientHeight*scale;}
  new ResizeObserver(resize).observe(stage);new ResizeObserver(resize).observe(top);resize();view('oblique');
  const ctx=top.getContext('2d'),colors=['#adb4a0','#f5f2e5','#263e5c'];
  function topView(people,frame){const w=top.width,h=top.height,pad=24,s=Math.min((w-2*pad)/L,(h-2*pad)/W),ox=(w-L*s)/2,oy=(h-W*s)/2;
    ctx.fillStyle='#617b55';ctx.fillRect(0,0,w,h);ctx.lineWidth=1.5;ctx.strokeStyle='#e0e7cf';ctx.strokeRect(ox,oy,L*s,W*s);ctx.beginPath();ctx.moveTo(ox+L*s/2,oy);ctx.lineTo(ox+L*s/2,oy+W*s);ctx.stroke();ctx.beginPath();ctx.arc(ox+L*s/2,oy+W*s/2,1.7*s,0,Math.PI*2);ctx.stroke();
    for(const x of [0,L]){ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(ox+x*s,oy+(g-gw/2)*s);ctx.lineTo(ox+x*s,oy+(g+gw/2)*s);ctx.stroke();}
    for(let team=1;team<=2;team++){const m=frame.metrics[team-1];if(m[0]<2)continue;const cx=ox+m[1]*s,cy=oy+m[2]*s;ctx.strokeStyle=colors[team];ctx.lineWidth=1;ctx.setLineDash([3,5]);for(const p of people.filter(p=>p.team===team)){ctx.beginPath();ctx.moveTo(cx,cy);ctx.lineTo(ox+p.x*s,oy+p.y*s);ctx.stroke();}ctx.setLineDash([]);ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(cx-5,cy);ctx.lineTo(cx+5,cy);ctx.moveTo(cx,cy-5);ctx.lineTo(cx,cy+5);ctx.stroke();}
    for(const p of people){const x=ox+p.x*s,y=oy+p.y*s,r=Math.max(4,s*.23);ctx.fillStyle=colors[p.team];ctx.strokeStyle=p.team===1?'#475143':'#f1f3e7';ctx.lineWidth=1.5;ctx.beginPath();if(p.team===0){ctx.moveTo(x,y-r);ctx.lineTo(x+r,y);ctx.lineTo(x,y+r);ctx.lineTo(x-r,y);ctx.closePath();}else ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.fillStyle='#f3f4e9';ctx.font=`${Math.max(10,s*.43)}px system-ui`;ctx.fillText(String(p.id),x+r+2,y-3);}
  }
  const state={scene,camera,controls,renderer,video,data,frame:-1,renderedPeople:[],topPeople:[],source:0};
  let previousFrame=-1;
  const names=['Jugadores observados','Centro longitudinal (m)','Centro transversal (m)','Longitud ocupada (m)','Amplitud ocupada (m)','Área de la envolvente (m²)','Separación media al rival (m)','Líneas geométricas sin rival'];
  function summarize(frame){document.getElementById('measurements').replaceChildren(...names.map((name,i)=>{const tr=document.createElement('tr');for(const text of [name,...frame.metrics.map((m,team)=>!m[0]||(i>=3&&i<=5&&m[0]<3)||(i>=6&&!frame.metrics[1-team][0])?'—':(i===0||i===7?String(Math.round(m[i])):m[i].toFixed(1)))]){const td=document.createElement('td');td.textContent=text;tr.append(td);}return tr;}));
    const a=frame.metrics[0][0],b=frame.metrics[1][0],u=frame.people.length-a-b;
    document.getElementById('coverage').textContent=`Equipos provisionales: blanco ${a}, negro/colorido ${b}, inciertos ${u}. ${frame.complete?'Cobertura estimada 5 contra 5; todavía sin validación manual.':'Cobertura parcial o incierta: no se clasifica como formación completa ni buena jugada.'}`;
    document.getElementById('phase').textContent=frame.source<1080?'Entrada en calor según el inicio informado por el autor (minuto 18 del original).':'Tramo posterior al inicio informado; no es detección automática del saque inicial.';
  }
  function frameAt(time){let lo=0,hi=data.frames.length-1;while(lo<hi){const m=Math.ceil((lo+hi)/2);if(data.frames[m].time<=time)lo=m;else hi=m-1;}return lo;}
  document.getElementById('time').oninput=e=>video.currentTime=Number(e.target.value);
  document.getElementById('play').onclick=async()=>{if(video.paused)await video.play();else video.pause();};
  video.addEventListener('play',()=>document.getElementById('play').textContent='Pausa');video.addEventListener('pause',()=>document.getElementById('play').textContent='Reproducir');
  const candidates=document.getElementById('candidates');
  if(!CONFIG.candidates.length)candidates.textContent='No hay ventanas con cobertura suficiente de ambos equipos. No se inventaron jugadas ni probabilidades.';
  for(const c of CONFIG.candidates){const button=document.createElement('button');button.textContent=`${Math.floor(c.presentation_seconds/60)}:${String(Math.floor(c.presentation_seconds%60)).padStart(2,'0')} · cambio de estructura`;button.onclick=()=>video.currentTime=Math.max(0,c.presentation_seconds-5);candidates.append(button);}
  document.getElementById('method').textContent=`Se reutilizaron los 15 minutos, sin otra inferencia GPU: ${CONFIG.summary.frames} instantes de geometría, cada unos 0,5 s. Equipos por evidencia de color en camisetas y trayectorias; ${CONFIG.summary.tracks} fragmentos de seguimiento. Los números no son personas identificadas. La pertenencia de equipo se estimó con todo el fragmento: es análisis retrospectivo, no predicción en vivo. Preparación ${CONFIG.preparation_seconds.toFixed(1)} s en CPU; datos del visor ${(CONFIG.binary.bytes/1e6).toFixed(2)} MB.`;
  function animate(){const time=Math.min(899.99,Math.max(0,video.currentTime||0)),index=frameAt(time),frame=data.frames[index],next=data.frames[Math.min(index+1,1799)];const gap=next.time-frame.time,alpha=gap>0&&gap<=.7?Math.max(0,Math.min(1,(time-frame.time)/gap)):0;
    const peers=new Map(next.people.map(p=>[p.id,p]));const people=frame.people.map(p=>{const q=peers.get(p.id);return q?{...p,x:p.x+(q.x-p.x)*alpha,y:p.y+(q.y-p.y)*alpha}:p;});
    pool.forEach((mesh,i)=>{mesh.visible=i<people.length;if(!mesh.visible)return;const p=people[i];mesh.position.set(p.x,0,p.y);mesh.userData.id=p.id;mesh.userData.shirt.material=materials[p.team];});
    state.frame=index;state.source=frame.source+(next.source-frame.source)*alpha;state.renderedPeople=people;state.topPeople=people;topView(people,frame);
    if(previousFrame!==index){summarize(frame);previousFrame=index;}
    document.getElementById('time').value=time;document.getElementById('clock').textContent=`${String(Math.floor(time/60)).padStart(2,'0')}:${String(Math.floor(time%60)).padStart(2,'0')} · fuente ${state.source.toFixed(2)} s`;
    controls.update();renderer.render(scene,camera);requestAnimationFrame(animate);
  }
  document.getElementById('status').textContent='Video, vista vertical y escena 3D sincronizados · posiciones interpoladas entre observaciones.';animate();return Object.assign(state,{frameAt,view});
}
init().then(value=>app=value).catch(error=>{document.getElementById('status').textContent='No se pudo iniciar el visor: '+error.message;console.error(error);});
