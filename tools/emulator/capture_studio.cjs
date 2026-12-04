/* Explicit local Studio QA/capture; clean browser, no personal profile or cloud. */
const fs=require('node:fs/promises'),path=require('node:path');
async function main(){
 const a={};for(let i=2;i<process.argv.length;i++)a[process.argv[i].slice(2)]=process.argv[++i];
 const base=new URL(a.url||'http://127.0.0.1:18765/studio/');if(base.hostname!=='127.0.0.1'||base.protocol!=='http:')throw Error('Local Studio only');
 await fs.mkdir(a.output,{recursive:false});const puppeteer=require(path.resolve(a.puppeteer));
 const browser=await puppeteer.launch({executablePath:a.browser,headless:true,defaultViewport:{width:1600,height:1200},args:['--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 const errors=[],proof={};try{
 const page=await browser.newPage();page.on('pageerror',e=>errors.push(String(e)));await page.setRequestInterception(true);page.on('request',r=>{const u=new URL(r.url());if(['data:','blob:'].includes(u.protocol)||u.origin===base.origin)r.continue();else r.abort()});
 const api=(route,data)=>page.evaluate(async({route,data})=>{const r=await fetch('/api/plaud/'+route,{method:data?'POST':'GET',headers:{'X-ABVX-Token':window.PLAUD_TOKEN,'Content-Type':'application/json'},...(data?{body:JSON.stringify(data)}:{})});return {status:r.status,...await r.json()}},{route,data});
 async function open(mode){base.search='?mode='+mode;await page.goto(base.href,{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>window.PocketStudio?.state().ready,{timeout:60000});await new Promise(r=>setTimeout(r,700))}
 async function canvas(name){const d=await page.evaluate(()=>document.getElementById('device').toDataURL('image/png').split(',')[1]);await fs.writeFile(path.join(a.output,name),Buffer.from(d,'base64'))}
 await open('plaud');await canvas('plaud-before.png');
 if(a.execute==='yes'){
 await api('enable',{enabled:true});await page.evaluate(async()=>{const r=await window.PocketStudio.command('session',{title:'QA · synthetic PLAUD capture'});document.getElementById('sessions').value=r.sessionId});
 // The new-session UI selects the returned session, just as a user would.
 await page.click('#newSession');await page.waitForFunction(()=>window.PocketStudio.state().selectedSession);
 const gesture=async(ms)=>{const p=await page.evaluate(()=>window.PocketStudio.buttonPoint());await page.mouse.move(p.x,p.y);await page.mouse.down();await new Promise(r=>setTimeout(r,ms));await page.mouse.up();await new Promise(r=>setTimeout(r,800))};
 await gesture(750);let s=await api('state');if(s.capture?.state!=='recording')throw Error('3D long press did not start');
 const sourceSwitch=await api('capture',{requestId:crypto.randomUUID(),sourceId:'mac_microphone',action:'start',sessionId:s.capture.sessionId});if(sourceSwitch.code!=='SOURCE_BUSY')throw Error('Recording source was not protected');
 await gesture(140);s=await api('state');if(s.capture.highlights.length!==1)throw Error('3D short press did not highlight');
 await canvas('plaud-recording.png');await gesture(750);s=await api('state');if(s.capture.state!=='saved')throw Error('3D long press did not save');proof.plaudGestures=true;
 // A cancelled gesture must not start another recording.
 const point=await page.evaluate(()=>window.PocketStudio.buttonPoint());await page.mouse.move(point.x,point.y);await page.mouse.down();await page.evaluate(()=>window.dispatchEvent(new Event('blur')));await page.mouse.up();await new Promise(r=>setTimeout(r,800));if((await api('state')).capture.state!=='saved')throw Error('Blur activated capture');proof.cancelGesture=true;
 if(a.mode==='combined'){
  await api('cardputer/start',{});await open('combined');await page.waitForFunction(()=>window.PocketEmulator.state().connected&&window.PocketEmulator.state().frames>=3,{timeout:90000});await page.screenshot({path:path.join(a.output,'combined-page.png'),fullPage:true});
  const saved=await page.evaluate(()=>window.PocketStudio.demo());proof.recording=saved;
 }else{const saved=await page.evaluate(()=>window.PocketStudio.demo());proof.recording=saved}
 await canvas('device-after.png');if(a.mode==='combined'){const raw=await page.evaluate(async()=>{const r=await fetch('/api/plaud/cardputer/frame.png',{headers:{'X-ABVX-Token':window.PLAUD_TOKEN}});return btoa(String.fromCharCode(...new Uint8Array(await r.arrayBuffer())))});await fs.writeFile(path.join(a.output,'cardputer-screen.png'),Buffer.from(raw,'base64'))}proof.state=await api('state');
 const sparse={mode:a.mode||'plaud',gestures:proof.plaudGestures,cancelGesture:proof.cancelGesture,recording:proof.recording,seq:proof.state.seq,artifacts:Object.keys(proof.state.artifacts).length,errors};
 await fs.writeFile(path.join(a.output,'browser-report.json'),JSON.stringify(sparse,null,2));
 }else{await page.screenshot({path:path.join(a.output,'page.png'),fullPage:true})}
 if(errors.length)throw Error(errors.join('\n'));console.log(JSON.stringify({output:a.output,proof:{gestures:proof.plaudGestures,cancelGesture:proof.cancelGesture,recording:proof.recording},errors}));
 }catch(e){try{const pages=await browser.pages();await pages.at(-1).screenshot({path:path.join(a.output,'failure.png'),fullPage:true});await fs.writeFile(path.join(a.output,'failure.txt'),String(e)+'\n'+errors.join('\n'))}catch{}throw e}finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
