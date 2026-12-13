/* PLAUD functional simulation; extends the canonical ADV viewer, never a firmware mock. */
export async function attachPlaud(ctx){
 const {THREE,GLTFLoader,renderer,scene,camera,controls,canvas,deviceModel,mode,cardputerState}=ctx;
 const $=id=>document.getElementById(id),token=window.PLAUD_TOKEN;
 let state=null,selected='',model=null,button=null,restY=0,lastPaint='',pressStart=0,pressed=false,busy=false,ackPulse=0,seenSeq=0;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 let artifactSignature='',artifactURLs=[];
 const fail=e=>{$('error').textContent=e.message||String(e)};
 async function api(path,body){const r=await fetch('/api/plaud/'+path,{method:body===undefined?'GET':'POST',headers:{'X-ABVX-Token':token,'Content-Type':'application/json'},...(body===undefined?{}:{body:JSON.stringify(body)})});let d=await r.json();if(!r.ok||d.ok===false)throw Error(`${d.code||'ERROR'} · ${d.error||'Unavailable'}`);return d}
 async function command(operation,body={}){const result=await api(operation,{...body,requestId:crypto.randomUUID(),sessionId:body.sessionId||selected});await refresh();return result.result}
 for(const a of document.querySelectorAll('[data-mode]'))a.classList.toggle('active',a.dataset.mode===mode);
 $('cardLabel').hidden=mode==='plaud';$('plaudLabel').hidden=mode==='cardputer';
 $('vmStart').hidden=$('vmStop').hidden=mode==='plaud';$('demoScene').hidden=mode==='cardputer';$('finish').hidden=mode==='cardputer';
 camera.left=mode==='combined'?-113:mode==='plaud'?-76:-64;camera.right=-camera.left;camera.top=-camera.left*1080/1920;camera.bottom=-camera.top;camera.updateProjectionMatrix();
 const lights=[];scene.traverse(o=>{if(o.isDirectionalLight&&o.castShadow)lights.push(o)});for(const l of lights)Object.assign(l.shadow.camera,{left:-120,right:120,top:100,bottom:-100});
 if(deviceModel)deviceModel.position.x=mode==='combined'?-52:0;
 const screen=document.createElement('canvas');screen.width=512;screen.height=224;
 const sc=screen.getContext('2d');const displayTexture=new THREE.CanvasTexture(screen);displayTexture.colorSpace=THREE.SRGBColorSpace;displayTexture.flipY=false;
 const wordmark=new Image();wordmark.src='/studio/plaud-wordmark.png';await wordmark.decode();
 if(mode!=='cardputer'){
  const asset=await new GLTFLoader().loadAsync('/studio/assets/plaud.glb');model=asset.scene;
  model.position.set(mode==='combined'?52:0,-7.65,0);model.rotation.y=0;scene.add(model);
  model.traverse(o=>{if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;if(o.name==='RecordButton'){button=o;restY=o.position.y}if(o.name==='Display'){o.material=new THREE.MeshBasicMaterial({map:displayTexture,toneMapped:false});o.castShadow=false}});
 }
 function view(name){renderer.shadowMap.needsUpdate=true;camera.zoom=name==='portrait'&&mode==='cardputer'?.66:name==='top'&&mode!=='plaud'?1.1:name==='detail'?1.3:.91;
  if(name==='top'||name==='portrait'){camera.position.set(0,170,.001);camera.up.set(0,0,-1)}else{camera.position.set(18,155,100);camera.up.set(0,1,0)}
  if(mode==='combined'){if(deviceModel)deviceModel.rotation.y=0;if(model)model.rotation.y=0}
  else if(mode==='plaud'&&model)model.rotation.y=0;
  else if(deviceModel)deviceModel.rotation.y=name==='portrait'?-Math.PI/2:0;
  camera.updateProjectionMatrix();controls.update();
 }
 $('front').onclick=()=>view('top');$('angle').onclick=()=>view('angle');$('portrait').onclick=()=>view('portrait');view('angle');
 $('finish').onchange=()=>{if(model)model.traverse(o=>{if(o.isMesh&&/black anodized|satin black/.test(o.material.name))o.material.color.set($('finish').value==='black'?'#252d36':'#a9b1b8')})};
 function paint(){const c=state?.capture,elapsed=c?.elapsed||0,recording=c?.state==='recording';
  const key=`${recording}:${Math.floor(elapsed)}:${c?.state}:${c?.highlights?.length}:${state?.enabled}`;if(key===lastPaint)return;lastPaint=key;
  sc.fillStyle='#000';sc.fillRect(0,0,512,224);
  if(!recording){sc.filter='invert(1)';sc.drawImage(wordmark,56,61,400,101);sc.filter='none'}
  else{sc.fillStyle=recording?'#ff665c':'#dce4df';sc.font='bold 32px monospace';sc.fillText(recording?'● REC':'SAVED',25,46);sc.fillStyle='#f0f3e8';sc.font='bold 92px monospace';sc.fillText(timer(elapsed),25,145);sc.fillStyle='#bdcbd0';sc.font='25px monospace';sc.fillText(`◇ ${c?.highlights?.length||0}`,25,195)}displayTexture.needsUpdate=true;
 }
 function timer(value){return `${String(Math.floor(value/60)).padStart(2,'0')}:${String(Math.floor(value%60)).padStart(2,'0')}`}
 const drafts=new Map(),fields=['note','recordingId','transcript','summary'];
 let generation=0;
 function selectSession(id){
  if(selected===id)return;
  if(selected)drafts.set(selected,fields.map(k=>$(k).value));
  selected=id;generation++;
  fields.forEach((k,i)=>{$(k).value=drafts.get(id)?.[i]??''});
  for(const k of ['transcriptFile','summaryFile','cardputerFile'])$(k).value='';
 }
 async function refresh(){state=await api('state');if(!selected||!state.sessions[selected])selectSession(state.selected_session||'');
  const current=$('sessions').value;$('sessions').replaceChildren();for(const s of Object.values(state.sessions).reverse()){const o=document.createElement('option');o.value=s.id;o.textContent=s.title;$('sessions').append(o)}$('sessions').value=selected;
  if(state.seq>seenSeq){if(state.events.some(e=>e.seq>seenSeq&&e.kind.startsWith('capture.')))ackPulse=performance.now()+180;seenSeq=state.seq}
  const capture=state.capture,active=capture?.state==='recording';if(active)$('source').value=capture.sourceId;
  $('enableLink').textContent=state.enabled?'PLAUD Link enabled':'Enable PLAUD Link';$('enableLink').classList.toggle('active',state.enabled);
  $('enableLink').disabled=active;$('source').disabled=active;$('sessions').disabled=active;
  for(const id of ['newSession','addNote','addMarker','importExport','film','demoScene'])$(id).disabled=!state.enabled;
  $('importVirtual').hidden=mode==='plaud';$('importVirtual').disabled=!selected||!state.enabled;
  $('export').disabled=!selected||!state.enabled;$('startCapture').disabled=mode==='cardputer'||!state.enabled||!selected||active;
  document.querySelectorAll('.panel')[1].hidden=mode==='cardputer'&&!active;
  $('stopCapture').disabled=$('highlight').disabled=!active;
  const speechFixture=state.fixtureKind==='prerecorded_synthetic_speech';
  $('source').options[0].textContent=speechFixture?'Demo Fixture · prerecorded synthetic speech':'Demo Fixture · synthetic tone';
  $('inputName').textContent=capture?.sourceId==='mac_microphone'?(capture.inputName||'Mac system input'):speechFixture?'Demo Fixture — prerecorded synthetic speech; not PLAUD or a live microphone':'Demo Fixture — no microphone is used';
  $('captureState').textContent=String(capture?.state||'idle').toUpperCase();$('captureTimer').textContent=timer(capture?.elapsed||0);
  const ids=state.sessions[selected]?.artifacts||[],signature=selected+':'+ids.join(',');
  if(signature!==artifactSignature){
   artifactSignature=signature;for(const url of artifactURLs)URL.revokeObjectURL(url);artifactURLs=[];
   $('artifacts').replaceChildren();
   for(const id of ids){
    const a=state.artifacts[id],li=document.createElement('li');li.textContent=`${a.kind} · ${a.provider} · ${a.sha256.slice(0,10)}`;$('artifacts').append(li);
    const response=await fetch('/api/plaud/artifact?id='+encodeURIComponent(id),{headers:{'X-ABVX-Token':token}});
    if(!response.ok){li.append(document.createTextNode(' · verification failed'));continue}
    if(signature!==artifactSignature)break;
    if(a.kind==='audio'){
     const audio=document.createElement('audio');audio.controls=true;audio.preload='metadata';audio.style.cssText='display:block;width:100%;margin-top:8px';
     const url=URL.createObjectURL(await response.blob());artifactURLs.push(url);audio.src=url;li.append(audio);
    }else{
     const details=document.createElement('details'),label=document.createElement('summary'),pre=document.createElement('pre');label.textContent='View '+a.kind;
     pre.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55';pre.textContent=await response.text();details.append(label,pre);li.append(details);
    }
   }
  }
  $('plaudLabel').textContent=`PLAUD · FUNCTIONAL SIMULATION · ${capture?.sourceId==='mac_microphone'?'MAC MICROPHONE':'DEMO FIXTURE'}`;
  const firmware=cardputerState();$('cardLabel').textContent=firmware.online===true&&firmware.frames>0?`CARDPUTER · LIVE FIRMWARE · frame ${firmware.frames}`:'CARDPUTER · QEMU OFFLINE';paint();return state;
 }
 $('sessions').onchange=()=>{selectSession($('sessions').value);refresh().catch(fail)};
 $('enableLink').onclick=()=>api('enable',{enabled:!state?.enabled}).then(refresh).catch(fail);
 $('newSession').onclick=()=>command('session',{title:$('sessionTitle').value}).then(r=>{selectSession(r.sessionId);return refresh()}).catch(fail);
 for(const [id,provider] of [['addNote','mac_note'],['addMarker','cardputer_marker']])$(id).onclick=()=>{const rev=generation,text=$('note').value;command('note',{text,provider}).then(()=>{if(rev===generation&&$('note').value===text)$('note').value=''}).catch(fail)};
 for(const kind of ['transcript','summary'])$(kind+'File').onchange=async e=>{try{const rev=generation,f=e.target.files[0];if(!f)return;if(f.size>2*1024*1024)throw Error('File exceeds 2 MiB');const text=await f.text();if(rev===generation&&e.target.files[0]===f)$(kind).value=text}catch(e){fail(e)}};
 $('cardputerFile').onchange=async e=>{try{const rev=generation,f=e.target.files[0];if(!f)return;if(!f||f.size>16384)throw Error('Session must be TXT, at most 16 KiB');const text=await f.text();if(rev!==generation||e.target.files[0]!==f)return;const r=await command('cardputer_import',{text});$('error').textContent=r.sourceState==='closed'?'Cardputer session imported':'Unfinished session imported; review it before combining'}catch(e){fail(e)}};
 $('importExport').onclick=()=>{const parts={};for(const k of ['transcript','summary'])if($(k).value.trim())parts[k]=$(k).value;command('import',{recordingId:$('recordingId').value,parts}).catch(fail)};
 $('importVirtual').onclick=async()=>{try{const result=await api('cardputer/import-notes',{sessionId:selected});await refresh();$('error').textContent=`Imported ${result.count} file(s) from virtual Cardputer SD; no physical device used`}catch(e){fail(e)}};
 $('export').onclick=async()=>{try{const r=await fetch('/api/plaud/export?id='+encodeURIComponent(selected),{headers:{'X-ABVX-Token':token}});if(!r.ok)throw Error((await r.json()).error);const url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download='pocket-session.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}catch(e){fail(e)}};
 async function capture(action,consent=false){if(busy)throw Error('SOURCE_BUSY · Wait for the operation acknowledgement');busy=true;try{return await command('capture',{action,sourceId:$('source').value,consent})}finally{busy=false}}
 async function start(){if($('source').value==='mac_microphone'){$('micConsent').showModal();return}return capture('start')}
 $('startCapture').onclick=()=>start().catch(fail);$('stopCapture').onclick=()=>capture('stop').catch(fail);$('highlight').onclick=()=>capture('highlight').catch(fail);
 $('micYes').onclick=()=>{$('micConsent').close();capture('start',true).catch(fail)};$('micNo').onclick=()=>$('micConsent').close();
 $('vmStart').onclick=()=>api('cardputer/start',{}).then(()=>{$('error').textContent='Cardputer is starting; wait for the firmware screen'}).catch(fail);
 $('vmStop').onclick=()=>api('cardputer/stop',{}).catch(fail);
 const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();let origin;
 function hits(e){if(!button)return false;const b=canvas.getBoundingClientRect();pointer.set((e.clientX-b.left)/b.width*2-1,-(e.clientY-b.top)/b.height*2+1);ray.setFromCamera(pointer,camera);return ray.intersectObject(button).length>0}
 function begin(at=performance.now()){pressStart=at;pressed=true;if(button)button.position.y=restY-.16}
 function cancel(){pressed=false;if(button)button.position.y=restY}
 function finish(at=performance.now()){if(!pressed)return;const duration=at-pressStart;cancel();if(duration>=600)(state?.capture?.state==='recording'?capture('stop'):start()).catch(fail);else if(state?.capture?.state==='recording')capture('highlight').catch(fail)}
 canvas.addEventListener('pointerdown',e=>{if(hits(e)){origin=[e.clientX,e.clientY];begin(e.timeStamp);controls.enabled=false;canvas.setPointerCapture(e.pointerId)}});
 canvas.addEventListener('pointerup',e=>{controls.enabled=true;if(pressed&&origin&&Math.hypot(e.clientX-origin[0],e.clientY-origin[1])<8)finish(e.timeStamp);else cancel()});
 canvas.addEventListener('pointercancel',()=>{cancel();controls.enabled=true});window.addEventListener('blur',()=>{cancel();controls.enabled=true});
 // R is reserved for PLAUD only when its view is selected or Alt is held.
 document.addEventListener('keydown',e=>{if(e.target.closest('input,textarea,select'))return;if(e.key.toLowerCase()==='r'&&(mode==='plaud'||e.altKey)){e.preventDefault();e.stopImmediatePropagation();if(!e.repeat)begin(e.timeStamp)}if(e.key.toLowerCase()==='f'){e.preventDefault();e.stopImmediatePropagation();document.body.classList.toggle('clean')}},true);
 document.addEventListener('keyup',e=>{if(e.key.toLowerCase()==='r'&&pressed)finish(e.timeStamp)},true);
 function clean(){document.body.classList.toggle('clean')}$('clean').onclick=$('leaveClean').onclick=clean;
 let recording=false;
 async function video(seconds=12,actions=[]){
  if(recording||seconds<1||seconds>60)throw Error('Use 1–60 seconds; one recording at a time');
  if(!state?.enabled)throw Error('Enable PLAUD Link first');
  if(actions.length>80||actions.some(a=>!Number.isFinite(a.at)||a.at<0||a.at>=seconds))throw Error('Invalid timeline');
  recording=true;$('film').disabled=true;const observed=[],acknowledged=[],initialSeq=state.seq;let lastKey=cardputerState().keys?.at(-1)?.seq||0;
  const captureBegan=performance.now();
  const target=document.createElement('canvas');target.width=1920;target.height=80;const out=target.getContext('2d');
  const hudTexture=new THREE.CanvasTexture(target);hudTexture.colorSpace=THREE.SRGBColorSpace;
  const hudMaterial=new THREE.MeshBasicMaterial({map:hudTexture,depthTest:false,depthWrite:false,toneMapped:false});
  const hud=new THREE.Mesh(new THREE.PlaneGeometry(1,1),hudMaterial);hud.renderOrder=99999;camera.add(hud);scene.add(camera);
  function draw(){out.fillStyle='#101a20';out.fillRect(0,0,1920,80);out.fillStyle='#d5e8dc';out.font='19px monospace';out.fillText('CAPTURE '+((performance.now()-captureBegan)/1000).toFixed(1)+'s',1685,27);
   if(mode!=='plaud')out.fillText($('cardLabel').textContent,24,57);if(mode!=='cardputer')out.fillText($('plaudLabel').textContent,mode==='combined'?920:24,57);
   const w=(camera.right-camera.left)/camera.zoom,h=(camera.top-camera.bottom)/camera.zoom;
   hud.scale.set(w,h*80/1080,1);hud.position.set(0,-h/2+h*40/1080,-1);hudTexture.needsUpdate=true;
   for(const e of cardputerState().keys||[]){if(e.seq>lastKey){observed.push({kind:'cardputer.key',...e});lastKey=e.seq}}
   renderer.render(scene,camera);
  }draw();const captureTimer=setInterval(draw,100);
  let job;try{job=await api('film/start',{mode})}catch(e){clearInterval(captureTimer);camera.remove(hud);hud.geometry.dispose();hudMaterial.dispose();hudTexture.dispose();recording=false;$('film').disabled=false;throw e}let sampling=true,sampleError=null;
  const sample=(async()=>{while(sampling){const beganFrame=performance.now();try{
    const blob=await new Promise(r=>canvas.toBlob(r,'image/png'));
    const r=await fetch('/api/plaud/film/frame?id='+job.jobId+'&at='+Math.max(.001,performance.now()-captureBegan).toFixed(3),{method:'POST',headers:{'X-ABVX-Token':token,'Content-Type':'image/png'},body:blob});
    if(!r.ok)throw Error((await r.json()).error);
   }catch(e){sampleError=e;break}await new Promise(r=>setTimeout(r,Math.max(0,100-(performance.now()-beganFrame))))}})();
  const began=captureBegan;
  try{
   for(const a of actions){await new Promise(r=>setTimeout(r,Math.max(0,began+a.at*1000-performance.now())));if(a.key)await window.PocketEmulator.press(a.key);else if(a.action)await capture(a.action);else if(a.view)view(a.view);else if(a.note)await command('note',{text:a.note,provider:'cardputer_marker'});else throw Error('Unsupported timeline action');acknowledged.push({at:a.at,action:a.action||a.key||a.view||'note',acknowledgedAt:(performance.now()-began)/1000})}
   await new Promise(r=>setTimeout(r,Math.max(200,began+seconds*1000-performance.now())));await refresh();sampling=false;await sample;if(sampleError)throw sampleError;
   const report={firmware_inputs:cardputerState().firmware_inputs||null,mode,seconds:(performance.now()-began)/1000,source:mode==='cardputer'?'live_firmware_emulation':state.capture?.sourceId==='mac_microphone'?'mac_microphone_visual_only':'functional_simulation_demo_fixture',canvas:[1920,1080],actions:acknowledged,
    events:[...observed,...state.events.filter(e=>e.seq>initialSeq).map(({seq,kind,observedAt})=>({seq,kind,observedAt}))]};
   const saved=await api('film/finish?id='+job.jobId,report);$('error').textContent='Saved locally: '+saved.file;return saved;
  }finally{sampling=false;await sample;clearInterval(captureTimer);camera.remove(hud);hud.geometry.dispose();hudMaterial.dispose();hudTexture.dispose();recording=false;$('film').disabled=false}

 }
 async function demo(){if(!state?.enabled)throw Error('Enable PLAUD Link first');if(state.capture?.state==='recording')throw Error('Stop the current capture first');if(mode!=='plaud'&&!cardputerState().frames)throw Error('Start Cardputer first');
  const s=await command('session',{title:'DEMO · Interview and personal notes'});selectSession(s.sessionId);$('source').value='plaud_fixture';if(mode!=='plaud'){await window.PocketEmulator.press('space');await new Promise(r=>setTimeout(r,400))}
  const actions=mode==='plaud'?[{at:1,action:'start'},{at:4,action:'highlight'},{at:6,note:'DEMO: Check the project detail at this point.'},{at:11,action:'stop'}]:[
   {at:.3,key:'up'},{at:.9,key:'up'},{at:1.6,key:'enter'},
   {at:3,key:'enter'},{at:4,action:'start'},{at:6,key:'enter'},
   {at:8,action:'highlight'},{at:10,note:'DEMO: Cardputer marker is visible in the firmware; export is a separate step.'},
   {at:12,key:'go'},{at:14,action:'stop'}];
  try{return await video(mode==='plaud'?16:20,actions)}catch(e){await refresh();if(state.capture?.state==='recording'&&state.capture.sourceId==='plaud_fixture'&&state.capture.sessionId===selected)await capture('stop');throw e}
 }
 $('film').onclick=()=>video().catch(fail);$('demoScene').onclick=()=>demo().catch(fail);
 window.PocketStudio={state:()=>({ready:true,mode,link:state,recording,selectedSession:selected}),command,capture,video,demo,view,
  buttonPoint:()=>{if(!button)throw Error('No PLAUD in this view');const p=new THREE.Vector3();button.getWorldPosition(p);p.project(camera);const b=canvas.getBoundingClientRect();return {x:b.left+(p.x+1)*b.width/2,y:b.top+(1-p.y)*b.height/2}}};
 function feedback(now){if(button)button.position.y=restY-((pressed||now<ackPulse)?.16:0);requestAnimationFrame(feedback)}requestAnimationFrame(feedback);
 await refresh();$('status').textContent='Local scene ready · physical devices and account are not connected';renderer.shadowMap.needsUpdate=true;setInterval(()=>refresh().catch(fail),500);
}
