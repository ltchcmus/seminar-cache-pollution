// Local browser walk-through with Node 24 and Chrome DevTools, no browser npm dependencies.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdir, mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

const chrome = process.env.DASHBOARD_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const base = process.env.DASHBOARD_URL || "http://127.0.0.1:8765";
const screenshots = "dashboard/screenshots";
const profile = await mkdtemp(join(tmpdir(), "cache-dashboard-browser-"));
const child = spawn(chrome, ["--headless=new","--no-first-run","--no-default-browser-check","--no-proxy-server",
  "--remote-debugging-port=0","--user-data-dir="+profile,"about:blank"], {stdio:["ignore","ignore","pipe"],windowsHide:true});
let ws;
const delay = ms=>new Promise(r=>setTimeout(r,ms));
async function until(action, timeout=20000) {
  const deadline=Date.now()+timeout;
  let last;
  do {
    try { const ret=await action();if(ret)return ret; } catch(e){last=e;}
    await delay(170);
  } while(Date.now()<deadline);
  throw new Error("Timed out: "+(last?.message||String(action)));
}
try {
  let stderr="";
  child.stderr.on("data", b=>{stderr+=b;});
  const listen=await until(()=>stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/)?.[1]);
  const port=new URL(listen).port;
  const tabs=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
  ws=new WebSocket(tabs.find(t=>t.type==="page").webSocketDebuggerUrl);
  await new Promise((res,rej)=>{ws.addEventListener("open",res,{once:true});ws.addEventListener("error",rej,{once:true});});
  const pending=new Map(); let serial=0; const errors=[];
  ws.addEventListener("message",ev=>{
    const json=JSON.parse(ev.data);
    if(json.method==="Runtime.exceptionThrown")errors.push(json.params.exceptionDetails.exception?.description||json.params.exceptionDetails.text);
    if(json.id && pending.has(json.id)){
      const [res,rej]=pending.get(json.id);pending.delete(json.id);
      if(json.error)rej(new Error(json.error.message));else res(json.result);
    }
  });
  const call=(method,params={})=>new Promise((res,rej)=>{
    const id=++serial;pending.set(id,[res,rej]);ws.send(JSON.stringify({id,method,params}));
  });
  const evalPage=async expression=>{
    const d=await call("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    if(d.exceptionDetails)throw new Error(d.exceptionDetails.exception?.description||d.exceptionDetails.text);
    return d.result.value;
  };
  const click=label=>evalPage("(()=>{const b=[...document.querySelectorAll('main button')].find(n=>n.textContent==="+JSON.stringify(label)+"); if(!b)throw new Error('missing button');b.click();return true;})()");
  const choose=(label,value)=>evalPage("(()=>{const label=[...document.querySelectorAll('main label')].find(n=>n.firstChild?.textContent==="+JSON.stringify(label)+");const n=label?.querySelector('select,input');if(!n)throw new Error('missing field');n.value="+JSON.stringify(value)+";n.dispatchEvent(new Event('change'));return n.value;})()");
  async function text(needle, timeout=20000) {
    try { await until(async()=> (await evalPage("document.querySelector('main').innerText")).toLowerCase().includes(needle.toLowerCase()),timeout); }
    catch(e) { throw new Error("Expected "+needle+"; "+await evalPage("document.querySelector('#flash').innerText + ' ' + document.querySelector('main').innerText.slice(-650)")); }
  }
  async function go(id,title) {
    await evalPage("location.hash="+JSON.stringify(id));
    await until(async()=>{
      const titleFound=await evalPage("document.querySelector('main h1')?.textContent");
      if(titleFound==="Unable to load this view")throw new Error(await evalPage("document.querySelector('main').innerText"));
      return titleFound?.toLowerCase()===title.toLowerCase();
    });
  }
  await mkdir(screenshots,{recursive:true});
  async function shot(name,width=1440) {
    await call("Emulation.setDeviceMetricsOverride",{width,height:950,deviceScaleFactor:1,mobile:false});
    await delay(160);
    const image=await call("Page.captureScreenshot",{format:"png",fromSurface:true});
    await writeFile(join(screenshots,name+".png"),Buffer.from(image.data,"base64"));
  }
  async function api(path,args) {
    const r=await fetch(base+path,args===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(args)});
    const data=await r.json();
    return {status:r.status,data};
  }
  async function awaitJob(operation,expectedExit=0,timeout=60000) {
    const latest=await until(async()=>{
      const {data}=await api("/api/jobs");
      const j=data.find(x=>x.operation===operation);
      return j?.exit!==null&&j?.exit!==undefined?j:null;
    },timeout);
    assert.equal(latest.exit,expectedExit,JSON.stringify(latest));
    console.log("JOB",operation,"exit",latest.exit,"observed",latest.completed,"id",latest.id);
    return latest;
  }
  async function freshJob(operation, button) {
    const ids=new Set((await api("/api/jobs")).data.map(j=>j.id));
    await click(button);
    return until(async()=> (await api("/api/jobs")).data.find(j=>j.operation===operation&&!ids.has(j.id)));
  }
  async function exerciseRunner() {
    await go("runner","Experiment runner");
    await freshJob("pilot","Run eight-run QA pilot");
    const ran=await awaitJob("pilot",0,900000);
    assert.equal(ran.completed,8);
    assert.ok(ran.project,"Each run uses its own PostgreSQL project");
    console.log("PASS complete dashboard-operated QA pilot",ran.output,ran.project);
    await shot("07-pilot-job");
    await freshJob("development","Run two-run development");
    await until(async()=> (await api("/api/jobs")).data.some(j=>j.operation==="development" &&
      j.state==="running" && j.completed===1),120000);
    await until(()=>evalPage("[...document.querySelectorAll('main button')].some(b=>b.textContent==='Request safe cancellation'&&!b.hidden)"));
    await click("Request safe cancellation");
    const cancelled=await awaitJob("development",130,120000);
    assert.equal(cancelled.state,"cancelled");
    assert.notEqual(cancelled.project,ran.project);
    console.log("PASS actual cooperative cancellation after first run",cancelled.output,cancelled.project);
  }
  await call("Runtime.enable");
  await call("Page.enable");
  await call("Emulation.setDeviceMetricsOverride",{width:1440,height:950,deviceScaleFactor:1,mobile:false});
  await call("Page.navigate",{url:base});
  await text("Can caching more make your database slower?");
  await until(()=>evalPage("document.querySelectorAll('#navigation a').length===11"));
  if(!process.argv.includes("--visualization-only")) await shot("01-overview");
  console.log("PASS home and 11 navigation entries");
  if(process.argv.includes("--runner-only")){
    await exerciseRunner();
  } else if(process.argv.includes("--visualization-only")){
    await go("charts","Research charts");
    const chartLoaded=()=>evalPage("document.querySelector('.supplement-figure img')?.naturalWidth > 0");
    await until(chartLoaded);
    await choose("Layer","db");
    await until(chartLoaded);
    await choose("Chart","capacity");
    await until(chartLoaded);
    await evalPage("document.querySelector('.supplement-figure').closest('section').scrollIntoView()");
    assert.equal(await evalPage("document.querySelector('.supplement-figure').parentNode.innerText.split('\\n').includes('null')"),false);
    await shot("08-supplementary-db");
    await choose("Chart","effects");
    await until(chartLoaded);
    await choose("Paired statistic","relative_change_pct");
    await until(chartLoaded);
    const png=await evalPage("document.querySelector('a[href*=format][href*=png]').href");
    const exported=await fetch(png);
    assert.equal(exported.status,200);
    assert.match(exported.headers.get("content-disposition"),/attachment/);
    await shot("09-supplementary-effects");
    await call("Emulation.setDeviceMetricsOverride",{width:430,height:950,deviceScaleFactor:1,mobile:true});
    assert.equal(await evalPage("document.documentElement.scrollWidth<=innerWidth"),true);
    assert.equal(errors.length,0,errors.join("\n"));
    console.log("PASS supplementary bundle, DB fallback, paired relative chart, PNG download and mobile layout");
  } else if(process.argv.includes("--capture")){
    await go("charts","Research charts");
    await evalPage("document.querySelector('svg.plot').scrollIntoView({block:'center'})");
    await shot("04-charts");
    await go("playground","Cache playground");
    await choose("Playback speed","260");
    await click("Play");
    await until(()=>evalPage("document.querySelector('.status-text').textContent.startsWith('Request ')"));
    await click("Pause");
    const frozenStep=await evalPage("document.querySelector('.status-text').textContent");
    await delay(620);
    assert.equal(await evalPage("document.querySelector('.status-text').textContent"),frozenStep);
    await click("Reset");
    await text("Step 0");
    await evalPage("document.querySelector('#presentation-toggle').click()");
    assert.equal(await evalPage("document.body.classList.contains('present')"),true);
    await evalPage("document.querySelector('#presentation-toggle').click()");
    await go("overview","Can caching more make your database slower?");
    await shot("06-overview-mobile",430);
    assert.equal(await evalPage("document.documentElement.scrollWidth<=innerWidth"),true);
    await go("charts","Research charts");
    assert.equal(await evalPage("document.documentElement.scrollWidth<=innerWidth"),true);
    console.log("PASS refreshed desktop and small-screen visual evidence");
  } else {
  await go("playground","Cache playground");
  for(let i=0;i<10;i++)await click("Next request");
  await text("Request 10 of 10");
  await shot("02-playground");
  await choose("Preset","counterexample");
  await until(()=>evalPage("document.querySelector('textarea').value==='a a b b a a b b'"));
  await text("Step 0");
  for(let i=0;i<8;i++)await click("Next request");
  await text("Request 8 of 8");
  await click("Previous step");await text("Request 7 of 8");
  console.log("PASS browser fixture, counterexample and backward replay");
  await go("live","HTTP & PostgreSQL lab");
  await click("Start demo");await text('"postgres": "ready"',90000);
  await click("Prepare database");await text('"schema"');
  await click("Seed demo keys");await text('"verified_rows": 4');
  await click("Inspect available keys");await text('"keys"');
  await click("Send repeated requests");await text('"db_select_attempts": 1');
  await shot("03-http-postgres");
  await choose("Policy","lru_twohit");await click("Reset cache");await text('"generation": 2');
  await click("Send repeated requests");await text('"db_select_attempts": 2');
  await click("Stop owned services");await text('"service": false');
  console.log("PASS real SQL + HTTP LRU 1 SELECT and Two-hit 2 SELECTs for a a a");
  await go("dataset","Dataset & workloads");
  await click("Inspect workload");await text("Workload rows");
  await click("Compare matched clean workload");await text("Matched clean control");
  await freshJob("offline","Prepare offline from local cache");await awaitJob("offline");
  await go("dataset","Dataset & workloads"); await freshJob("prepare","Prepare & generate workloads online");await awaitJob("prepare",0,120000);
  await go("dataset","Dataset & workloads"); await freshJob("inputs","Verify dashboard inputs");await awaitJob("inputs");
  console.log("PASS input browsing, offline preparation and verification");
  await go("runner","Experiment runner");
  await freshJob("dry-run","Dry-run official matrix");await awaitJob("dry-run");
  await freshJob("smoke","Run fixture smoke");await awaitJob("smoke",0,120000);
  await go("results","Results explorer");await text("Source SHA");
  await go("charts","Research charts");await text("Figure gallery");
  await until(()=>evalPage("document.querySelector('svg.plot')!==null && document.querySelectorAll('.gallery img').length===20"));
  await evalPage("document.querySelector('svg.plot').scrollIntoView({block:'center'})");
  await shot("04-charts");
  await go("recovery","Recovery & statistics");await text("Matched clean control");
  await go("evidence","Evidence & export");
  await choose("Artifact","claims.csv"); await click("Inspect artifact");await text("Claims lineage");
  await click("Inspect claim sources");await text("raw/");
  const claim=await evalPage("[...document.querySelectorAll('main button')].find(b=>b.textContent.startsWith('raw/'))?.textContent");
  assert.ok(claim);await click(claim);await text("Text preview");
  await shot("05-evidence");
  await go("verification","Evidence verification");
  await freshJob("verify","Run verifier");await awaitJob("verify",0,150000);
  await choose("Scope","raw");await freshJob("verify","Run verifier");await awaitJob("verify",0,150000);
  await choose("Scope","official");await freshJob("verify","Run verifier");
  await awaitJob("verify",1);
  console.log("PASS actual charts, 20 gallery images, claims lineage, completed and official-rejection verification");
  await go("guide","Seminar guide");await click("Next");await text("Step 2 / 8");
  await click("Previous");await text("Step 1 / 8");
  await go("overview","Can caching more make your database slower?");
  await shot("06-overview-mobile",430);
  assert.equal(await evalPage("document.documentElement.scrollWidth<=innerWidth"),true);
  assert.deepEqual(errors,[]);
  console.log("PASS all screens and responsive layout with no uncaught browser errors");
  if(process.argv.includes("--pilot")){
    await exerciseRunner();
  }
  }
} finally {
  if(ws)ws.close();
  child.kill();
}
