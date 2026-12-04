/* Bounded local-only whole-device capture for Framewright. No authenticated profile. */
const fs=require('node:fs/promises');const path=require('node:path');
async function main(){
 const args={};for(let i=2;i<process.argv.length;i++){const k=process.argv[i];if(k==='--execute')args.execute=true;else args[k.slice(2)]=process.argv[++i]}
 for(const name of ['puppeteer','browser','output'])if(!args[name])throw Error(`Missing --${name}`);
 const url=new URL(args.url||'http://127.0.0.1:17865/');if(url.hostname!=='127.0.0.1'||url.protocol!=='http:'||url.pathname!=='/')throw Error('Local emulator root URL required');
 const output=path.resolve(args.output);await fs.mkdir(output,{recursive:false});
 const puppeteer=require(path.resolve(args.puppeteer));const browser=await puppeteer.launch({executablePath:path.resolve(args.browser),headless:true,defaultViewport:{width:1600,height:1180},args:['--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling','--disable-renderer-backgrounding']});
 const errors=[];
 try{
  const page=await browser.newPage();page.on('pageerror',e=>errors.push(String(e)));
  await page.setRequestInterception(true);page.on('request',r=>{const target=new URL(r.url());if(['data:','blob:'].includes(target.protocol)||target.origin===url.origin)r.continue();else r.abort()});
  await page.goto(url.href,{waitUntil:'domcontentloaded',timeout:30000});
  // A static launcher can legitimately stop after three dirty-frame updates.
  await page.waitForFunction(()=>window.PocketEmulator?.state().ready&&window.PocketEmulator.state().frames>=1,{timeout:60000});
  await page.evaluate(()=>window.PocketEmulator.view('angle'));
  // Click the actual second-row, leftmost CAD key, rather than call press().
  await new Promise(r=>setTimeout(r,500));
  const beforeTab=await page.evaluate(()=>window.PocketEmulator.state().key_seq);
  const tab=await page.evaluate(()=>window.PocketEmulator.keyPoint('tab'));
  await page.mouse.click(tab.x,tab.y);
  await page.waitForFunction(seq=>window.PocketEmulator.state().key_seq>=seq+2,{timeout:45000},beforeTab);
  const tabState=await page.evaluate(async()=>await (await fetch('/state')).json());
  if(!tabState.keys.some(e=>e.seq>beforeTab&&e.row===1&&e.col===0&&e.down===1))throw Error('Tab click did not reach its hardware matrix position');
  await page.screenshot({path:path.join(output,'before-page.png'),fullPage:true});
  async function saveCanvas(name){const data=await page.evaluate(()=>document.querySelector('#device').toDataURL('image/png').split(',')[1]);await fs.writeFile(path.join(output,name),Buffer.from(data,'base64'))}
  await new Promise(r=>setTimeout(r,1500));await saveCanvas('device-before.png');let saved=null;
  if(args.execute){
   if(!args['run-directory']||!args.actions)throw Error('Recording requires --run-directory and --actions');
   const actions=JSON.parse(await fs.readFile(args.actions,'utf8'));
   saved=await page.evaluate(async({actions})=>{await window.PocketEmulator.press('space');await new Promise(r=>setTimeout(r,400));return window.PocketEmulator.record(18,actions)},{actions});
   if(!/^device-demo-\d+\.webm$/.test(saved.file)||!/^device-demo-\d+\.json$/.test(saved.report))throw Error('Unexpected artifact response');
   await fs.copyFile(path.join(args['run-directory'],saved.file),path.join(output,'source.webm'));
   await fs.copyFile(path.join(args['run-directory'],saved.report),path.join(output,'source-report.json'));
   const receipt=JSON.parse(await fs.readFile(path.join(output,'source-report.json'),'utf8'));const expectedKeys=actions.filter(a=>a.key).length*2,expectedGo=actions.filter(a=>a.key==='go').length;if(receipt.observed_keys.length!==expectedKeys||receipt.go_sampled_clicks_delta!==expectedGo)throw Error('Observed inputs do not match the capture timeline');
  }
  await saveCanvas('device-after.png');
  const state=await page.evaluate(()=>window.PocketEmulator.state());if(state.held.length)throw Error('Capture ended with a held key');
  await fs.writeFile(path.join(output,'browser-report.json'),JSON.stringify({url:url.href,state,errors,executed:!!args.execute,saved},null,2));
  if(errors.length)throw Error(errors.join('\n'));
  console.log(JSON.stringify({output,state,executed:!!args.execute}));
 }catch(e){try{const pages=await browser.pages();const current=pages[pages.length-1];const state=await current.evaluate(()=>window.PocketEmulator?.state());await fs.writeFile(path.join(output,'failure.json'),JSON.stringify({error:String(e),state,errors},null,2));await current.screenshot({path:path.join(output,'failed-page.png'),fullPage:true})}catch{}throw e}finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
