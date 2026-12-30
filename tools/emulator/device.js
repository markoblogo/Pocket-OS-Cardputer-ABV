import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const studio=Boolean(document.querySelector('[data-studio]')),studioMode=['plaud','cardputer','combined'].includes(new URLSearchParams(location.search).get('mode'))?new URLSearchParams(location.search).get('mode'):'combined';
const integrated=studio||location.pathname==='/emulator/';
const apiBase=integrated?'/api/plaud/cardputer':'';
function firmwareFetch(path,options={}){return fetch(apiBase+path,{...options,headers:{...(options.headers||{}),...(integrated?{'X-ABVX-Token':window.PLAUD_TOKEN}:{})}})}
const canvas=document.querySelector('#device'),status=document.querySelector('#status'),error=document.querySelector('#error');
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
renderer.setSize(studio?1920:1600,studio?1080:1000,false);renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
renderer.shadowMap.enabled=true;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
const scene=new THREE.Scene();scene.background=new THREE.Color('#20272d');
const camera=new THREE.OrthographicCamera(-56,56,35,-35,.1,600);
const controls=new OrbitControls(camera,canvas);controls.enableDamping=true;controls.dampingFactor=.12;controls.target.set(0,2,0);controls.minZoom=.65;controls.maxZoom=3;
let deviceModel;
function view(mode){renderer.shadowMap.needsUpdate=true;if(deviceModel)deviceModel.rotation.y=mode==='portrait'?-Math.PI/2:0;camera.up.set(0,1,0);camera.zoom=.86;if(mode==='portrait')camera.zoom=.64;if(mode==='front'||mode==='portrait'){camera.position.set(0,150,.01);camera.up.set(0,0,-1)}else camera.position.set(25,125,80);camera.updateProjectionMatrix();controls.update()}
view('angle');
scene.add(new THREE.HemisphereLight('#ffffff','#7e8987',2.2));
function light(position,intensity){const l=new THREE.DirectionalLight('#fff8ef',intensity);l.position.set(...position);scene.add(l);return l}
const key=light([-45,100,45],3.2);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-70,right:70,top:70,bottom:-70,near:1,far:220});key.shadow.normalBias=.07;
light([60,55,-55],2.2);
const ground=new THREE.Mesh(new THREE.PlaneGeometry(800,800),new THREE.MeshStandardMaterial({color:'#273139',roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=-9.15;ground.receiveShadow=true;scene.add(ground);
const cable=new THREE.Group();cable.visible=false;scene.add(cable);
function plug(x,length,radius,color){const n=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,length,24),new THREE.MeshStandardMaterial({color,metalness:color==='#909b9f'?.8:0,roughness:.4}));n.rotation.z=Math.PI/2;n.position.set(x,3,-17);cable.add(n)}
plug(-44.5,6,1.45,'#909b9f');plug(-49,4.5,2,'#171b20');
const cord=new THREE.CatmullRomCurve3([new THREE.Vector3(-51,3,-17),new THREE.Vector3(-58,2,-17),new THREE.Vector3(-65,-4,-10),new THREE.Vector3(-62,-8,6),new THREE.Vector3(-51,-9,19)]);
cable.add(new THREE.Mesh(new THREE.TubeGeometry(cord,60,.75,10,false),new THREE.MeshStandardMaterial({color:'#11171c',roughness:.7})));
const lcdCanvas=document.createElement('canvas');lcdCanvas.width=240;lcdCanvas.height=135;
const lcdContext=lcdCanvas.getContext('2d');const texture=new THREE.CanvasTexture(lcdCanvas);texture.colorSpace=THREE.SRGBColorSpace;texture.flipY=false;texture.magFilter=THREE.NearestFilter;texture.minFilter=THREE.NearestFilter;texture.generateMipmaps=false;
const keys=new Map(),rest=new Map(),pulses=new Map(),held=new Set();let ready=false,frame=0,lastSeq=0,animations=0,lastState={},recording=false,latestSaved=null;
let reportEvents=[],reportActions=[];
const sticky=new Set();
const rows=[['esc','1','2','3','4','5','6','7','8','9','0','-','=','del'],['tab','q','w','e','r','t','y','u','i','o','p','[',']','\\'],['fn','shift','a','s','d','f','g','h','j','k','l',';',"'",'enter'],['ctrl','opt','alt','z','x','c','v','b','n','m',',','.','/','space']];
async function press(key,action="tap"){if(key==='reset'){const r=await firmwareFetch('/reset',{method:'POST'});if(!r.ok)throw Error('Virtual reset failed');pulses.set('BUTTON_RESET',performance.now()+200);return r.json()}const r=await firmwareFetch('/input',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,action})});if(!r.ok)throw Error(`Input rejected: ${r.status}`);const receipt=await r.json();if(receipt.ticket){const deadline=performance.now()+45000;while(lastSeq<receipt.ticket){if(performance.now()>deadline)throw Error(`Firmware key acknowledgement timed out: ticket ${receipt.ticket}, observed ${lastSeq}, backend ${lastState.key_events}`);await new Promise(r=>setTimeout(r,40))}}return receipt}
function snapshot(){return {ready,screen:lastState.ui_screen===undefined?undefined:lastState.ui_screen&65535,displayOff:Boolean(lastState.ui_screen&65536),launcherIndex:lastState.ui_launcher_index,firmware_inputs:lastState.firmware_inputs,connected:lastState.online===true,frames:frame,key_seq:lastSeq,animations,recording,saved:latestSaved,view:'device-3d',go_sampled_clicks:lastState.go_sampled_clicks||0,source:'emulated-st7789',held:[...held]}}
function keyPoint(key){const row=rows.findIndex(r=>r.includes(key));if(row<0)throw Error('Unknown key');const n=keys.get(`KEY_${row}_${rows[row].indexOf(key)}`);if(!n)throw Error('Model not ready');const p=new THREE.Vector3();n.getWorldPosition(p);p.project(camera);const b=canvas.getBoundingClientRect();return {x:b.left+(p.x+1)*b.width/2,y:b.top+(1-p.y)*b.height/2}}
window.PocketEmulator={canvas,state:snapshot,press,view,keyPoint};
try{
 if(studio&&studioMode==='plaud'){ready=true}else{
 const gltf=await new GLTFLoader().loadAsync('/assets/cardputer-adv.glb');scene.add(gltf.scene);deviceModel=gltf.scene;deviceModel.add(cable);
 gltf.scene.traverse(n=>{if(!n.isMesh)return;n.castShadow=true;n.receiveShadow=true;const palette={'Printed black':'#151719','Printed blue':'#286a9c','Printed orange':'#e04e46','Printed opt green':'#28a78a','STAMP S3A red':'#d94c53'};if(palette[n.material.name])n.material=new THREE.MeshBasicMaterial({color:palette[n.material.name],toneMapped:false,side:THREE.DoubleSide});if(n.material.name==='Stamp reference markings')n.material=new THREE.MeshBasicMaterial({map:n.material.map,toneMapped:false});if(n.name==='LCD_SCREEN'){n.material=new THREE.MeshBasicMaterial({map:texture,toneMapped:false});n.castShadow=false}
 if(n.name.startsWith('KEY_')||n.name==='BUTTON_GO'||n.name==='BUTTON_RESET'){n.material=n.material.clone();keys.set(n.name,n);rest.set(n.name,n.position.y)}});
 if(keys.size!==58)throw Error(`Expected 56 keys, Go and Reset; got ${keys.size}`);
 renderer.shadowMap.needsUpdate=true;ready=true;}
}catch(e){error.textContent=e.message;console.error(e)}
let lastRender=-100;
// Optional desktop-media build: firmware chooses/validates MP3, Mac owns output.
// This is explicitly separate from emulating the ADV I2S speaker hardware.
const hostPlayer=new Audio();let hostMusicFile='',hostMusicURL='',hostMusicGeneration=0;
async function updateHostMusic(music){
 if(!music?.playing){hostPlayer.pause();hostPlayer.currentTime=0;hostMusicFile='';hostMusicGeneration++;return}
 hostPlayer.volume=Math.max(0,Math.min(1,(music.volume||0)/255));
 const clip=/^([A-F0-9]{8}\.PAV)\.(\d+)$/.exec(music.file);
 const pos=clip?Number(clip[2])/12:0;
 const name=clip?clip[1]+'.'+Math.floor(pos/15)+'.wav':music.file;
 if(name===hostMusicFile){
  if(clip&&hostPlayer.readyState>=2&&Math.abs(hostPlayer.currentTime-pos%15)>.24)hostPlayer.currentTime=pos%15;
  return;
 }
 hostMusicFile=name;const generation=++hostMusicGeneration;
 const response=await firmwareFetch('/media/'+encodeURIComponent(name));
 if(!response.ok){hostMusicFile='';throw Error('Host audio source unavailable')}
 const blob=await response.blob();if(generation!==hostMusicGeneration)return;
 hostPlayer.pause();if(hostMusicURL)URL.revokeObjectURL(hostMusicURL);
 hostMusicURL=URL.createObjectURL(blob);hostPlayer.src=hostMusicURL;
 if(clip)hostPlayer.currentTime=pos%15;
 try { await hostPlayer.play(); }
 catch(e) {
  if(e.name!=='NotAllowedError') throw e;
  error.textContent='Click or press a key to enable audio';
  const unlock=()=>{
   window.removeEventListener('pointerdown',unlock);
   window.removeEventListener('keydown',unlock);
   error.textContent='';
   if(hostMusicFile)hostPlayer.play().catch(e=>error.textContent=e.message);
  };
  window.addEventListener('pointerdown',unlock);
  window.addEventListener('keydown',unlock);
 }
}
hostPlayer.onended=()=>{if(hostMusicFile.toLowerCase().endsWith('.mp3'))press('right').catch(e=>error.textContent=e.message)};
window.PocketHostAudio={state:()=>({source:'host_media_output',file:hostMusicFile,playing:!hostPlayer.paused,time:hostPlayer.currentTime,volume:hostPlayer.volume}),element:hostPlayer};
function animate(now){requestAnimationFrame(animate);if(now-lastRender<1000/30)return;lastRender=now;for(const [name,n] of keys){const active=held.has(name)||(pulses.get(name)||0)>now;n.position.y=rest.get(name)-(active?.65:0);n.material.emissive.set(active?'#ff8b38':'#000');n.material.emissiveIntensity=active?.6:0}controls.update();renderer.render(scene,camera)}requestAnimationFrame(animate);
let suspended=false, pendingPoll=null;
window.setVirtualBoardPaused=async value=>{
 suspended=value;
 if(value){
  await pendingPoll;
  await updateHostMusic(null);
 }else if(!pendingPoll)poll();
};
function poll(){
 if(suspended||pendingPoll)return;
 pendingPoll=readBoard().finally(()=>{pendingPoll=null;if(!suspended)setTimeout(poll,100)});
}
async function readBoard(){try{const r=await firmwareFetch('/state',{cache:'no-store'});if(!r.ok)throw Error('Firmware unavailable');if(r.ok){const s=await r.json();lastState={...s,online:true};frame=s.frames;cable.visible=s.host_audio?.route==='headphones';for(const e of s.keys||[]){if(e.seq<=lastSeq)continue;lastSeq=e.seq;const name=e.row===4?'BUTTON_GO':`KEY_${e.row}_${e.col}`;if(e.down){held.add(name);pulses.set(name,performance.now()+450);animations++}else held.delete(name);if(recording)reportEvents.push(e)}
 if(!recording)status.textContent=integrated&&!studio ? `LIVE · ${frame} frames · ${lastSeq} key events` : `LIVE / frame ${frame} / keys ${lastSeq} / 56 + Go / Mac: ${s.host_audio?.route||'unknown'}${s.music?.playing?' / HOST AUDIO':''}`;
 if(s.music)updateHostMusic(s.music).catch(e=>error.textContent=e.message);
 const image=await firmwareFetch('/frame.png',{cache:'no-store'});if(image.ok){const bitmap=await createImageBitmap(await image.blob());lcdContext.drawImage(bitmap,0,0);bitmap.close();texture.needsUpdate=true}}}catch(e){lastState={...lastState,online:false};status.textContent='Emulator unavailable'}}if(!studio||studioMode!=='plaud')poll();
const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();let downPoint;
canvas.addEventListener('pointerdown',e=>downPoint=[e.clientX,e.clientY]);
canvas.addEventListener('pointerup',e=>{if(!downPoint||Math.hypot(e.clientX-downPoint[0],e.clientY-downPoint[1])>5)return;const box=canvas.getBoundingClientRect();pointer.set((e.clientX-box.left)/box.width*2-1,-(e.clientY-box.top)/box.height*2+1);ray.setFromCamera(pointer,camera);const hit=ray.intersectObjects([...keys.values()])[0];if(hit){const name=hit.object.name;if(name==='BUTTON_GO')press('go');else if(name==='BUTTON_RESET')press('reset');else{const [,r,c]=name.split('_');const k=rows[+r][+c];if(['fn','shift','ctrl','alt','opt'].includes(k)){const active=sticky.has(k);press(k,active?'up':'down');if(active)sticky.delete(k);else sticky.add(k)}else press(k)}}});
document.querySelector('#front').onclick=()=>view('front');document.querySelector('#angle').onclick=()=>view('angle');document.querySelector('#portrait').onclick=()=>view('portrait');
document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>press(b.dataset.key).catch(e=>error.textContent=e.message));
const map={Tab:'tab',ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right',Enter:'enter',Escape:'back',Home:'go',Backspace:'del',' ':'space'};
document.addEventListener('keyup',e=>{if(e.target.closest('input,textarea,select,[contenteditable]')||(studio&&studioMode==='plaud'))return;if(e.key==='Shift')press('shift','up')});
document.addEventListener('keydown',e=>{if(e.target.closest('input,textarea,select,[contenteditable]')||(studio&&studioMode==='plaud'))return;if(e.key==='Shift'){if(!e.repeat)press('shift','down');return}if(e.metaKey||e.ctrlKey||e.altKey||e.repeat)return;const k=map[e.key]||(e.key.length===1?e.key.toLowerCase():null);if(k){e.preventDefault();press(k).catch(e=>error.textContent=e.message)}});
async function record(seconds=12,actions=[]){
 if(!ready||recording)throw Error('Viewer not ready or already recording');
 if(!Number.isFinite(seconds)||seconds<1||seconds>60)throw Error('Use 1–60 seconds');
 let previous=-1;for(const a of actions){if(!Number.isFinite(a.at)||a.at<0||a.at>=seconds||a.at<previous||!(typeof a.key==='string'||['front','angle','portrait'].includes(a.view)))throw Error('Invalid timeline');previous=a.at}
 recording=true;reportEvents=[];reportActions=[];document.querySelector('#record').disabled=true;
 const start=performance.now(),stream=canvas.captureStream(30),chunks=[];
 const type=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm;codecs=vp8';
 const recorder=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:8000000});
 recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
 const stopped=new Promise((resolve,reject)=>{recorder.onstop=resolve;recorder.onerror=reject});
 const timers=[];const initialFrame=frame,initialGoClicks=lastState.go_sampled_clicks||0;
 recorder.start(250);status.textContent='REC / whole device';
 try{
  for(const a of actions){await new Promise(r=>setTimeout(r,Math.max(0,start+a.at*1000-performance.now())));if(performance.now()-start>60000)throw Error('Capture exceeded 60 seconds');const receipt=a.view?(view(a.view),null):await press(a.key);reportActions.push({...a,acknowledged_at:(performance.now()-start)/1000,ticket:receipt?.ticket})}
  await new Promise(resolve=>setTimeout(resolve,Math.max(300,start+seconds*1000-performance.now())));recorder.stop();await stopped;
  const blob=new Blob(chunks,{type:'video/webm'});
  const report={kind:'cardputer-adv-whole-device',requested_seconds:seconds,seconds:(performance.now()-start)/1000,fps:30,audio:'NOT_CAPTURED',initial_frame:initialFrame,final_frame:frame,go_sampled_clicks:lastState.go_sampled_clicks||0,go_sampled_clicks_delta:(lastState.go_sampled_clicks||0)-initialGoClicks,actions:reportActions,observed_keys:reportEvents,key_animation_min_ms:150,canvas:[1600,1000],host_audio:lastState.host_audio||{route:'unknown'},view:'official-geometry-with-reconstructed-markings'};
  const response=await fetch('/recording',{method:'POST',headers:{'Content-Type':'video/webm','X-Capture-Report':JSON.stringify(report)},body:blob});if(!response.ok)throw Error(`Save failed: ${response.status}`);latestSaved=await response.json();status.textContent=`SAVED / ${latestSaved.file}`;return latestSaved;
 }finally{if(recorder.state!=='inactive')recorder.stop();timers.forEach(clearTimeout);stream.getTracks().forEach(t=>t.stop());recording=false;document.querySelector('#record').disabled=false}
}
window.PocketEmulator.record=record;
if(document.querySelector('#record'))document.querySelector('#record').onclick=()=>record().catch(e=>error.textContent=e.message);

if(document.querySelector('#demo'))document.querySelector('#demo').onclick=async()=>{try{const actions=await (await fetch('/demo-games.json')).json();document.querySelector('#demo').disabled=true;await press('space');await new Promise(r=>setTimeout(r,400));await record(18,actions)}catch(e){error.textContent=e.message}finally{document.querySelector('#demo').disabled=false}};

if(studio){const {attachPlaud}=await import('/studio/plaud_scene.js');await attachPlaud({THREE,GLTFLoader,renderer,scene,camera,controls,canvas,deviceModel,keys,mode:studioMode,cardputerState:()=>lastState});}
