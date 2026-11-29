"use strict";

const pages = [
  ["overview","Research overview","Explore"], ["playground","Cache playground","Explore"],
  ["live","HTTP & PostgreSQL","Explore"], ["dataset","Dataset & workloads","Explore"],
  ["runner","Experiment runner","Experiments"], ["results","Results explorer","Experiments"],
  ["charts","Research charts","Experiments"], ["recovery","Recovery & statistics","Experiments"],
  ["verification","Verification","Evidence"], ["evidence","Evidence & export","Evidence"],
  ["guide","Seminar guide","Evidence"]
];
const names = {lru_all:"LRU",lru_twohit:"Two-hit",lfu_all:"LFU"};
const main = document.querySelector("main");
const flash = document.querySelector("#flash");
let tick, playTimer, revision = 0, selectedBundle, evidenceFile, demoPreset = "original";
const fmt = value => value === null || value === undefined || value === "" ? "Unavailable" :
  typeof value === "object" ? JSON.stringify(value) : String(value);
function h(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs || {})) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== false) node.setAttribute(k, v === true ? "" : v);
  }
  for (const item of children.flat(Infinity)) {
    if (item !== null && item !== undefined) node.append(item instanceof Node ? item : String(item));
  }
  return node;
}

function svgNode(tag, attrs, text) {
  const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
  for(const [k,v] of Object.entries(attrs||{}))n.setAttribute(k,v);
  if(text!==undefined)n.textContent=text;
  return n;
}
function plot(series, unit, labels) {
  const groups=series.filter(s=>s.points.length);
  if(!groups.length)return element("p","Unavailable for the selected filters. Missing measurements are left blank.","muted");
  const data=groups.flatMap(s=>s.points);
  const lo=Math.min(0,...data.map(p=>p.y)), rawHi=Math.max(...data.map(p=>p.y),0);
  const hi=rawHi===lo?lo+1:rawHi;
  const x=i=>75+i*600/Math.max(1,labels.length-1);
  const y=v=>205-165*(v-lo)/(hi-lo);
  const svg=svgNode("svg",{viewBox:"0 0 750 270",class:"plot",role:"img","aria-label":"Measured values in "+unit});
  const add=(t,a,v)=>svg.append(svgNode(t,a,v));
  for(const v of new Set([hi,0,lo])) {
    add("line",{x1:62,x2:716,y1:y(v),y2:y(v),class:"axis",opacity:v===0?0.8:.24});
    add("text",{x:56,y:y(v)+4,"text-anchor":"end"},String(Number(v.toPrecision(4))));
  }
  add("text",{x:62,y:22},unit);
  const skip=Math.max(1,Math.ceil(labels.length/7));
  labels.forEach((label,i)=>{if(i%skip===0||i===labels.length-1)add("text",{x:x(i),y:235,"text-anchor":"middle"},label);});
  for(const [idx,s] of groups.entries()) {
    if(s.line) {
      const segments=[];
      let current=[];
      for(const p of s.points) {
        if(current.length && p.x!==current.at(-1).x+1){segments.push(current);current=[];}
        current.push(p);
      }
      if(current.length)segments.push(current);
      for(const group of segments)add("polyline",{points:group.map(p=>[x(p.x),y(p.y)].join(",")).join(" "),class:"series "+s.cls});
    }
    for(const p of s.points) {
      const description=s.label+" · "+p.label+" · "+p.y+" "+unit;
      const dot=svgNode("circle",{cx:x(p.x)+(s.line?0:(idx-(groups.length-1)/2)*7),cy:y(p.y),r:4,
        class:"marker "+s.cls,tabindex:"0","aria-label":description});
      dot.append(svgNode("title",{},description));
      svg.append(dot);
    }
  }
  return h("div",{class:"stack"},svg,actions(...groups.map(s=>element("span","● "+s.label,s.cls))));
}
const goodNumber=v=>v!==null&&v!==undefined&&v!==""&&Number.isFinite(Number(v));

const chartFields = {
  view:["Chart","views"], layer:["Layer","layers"], trace:["Trace","traces"], metric:["Metric","metrics"],
  capacity:["Capacity","capacities"], scan:["Scan","scans"], policy:["Policy","policies"],
  statistic:["Paired statistic","statistics"], repeat:["Repeat","repeats"]
};
function chartPoint(row, unit) {
  if (row.backend !== undefined) {
    const values=[row.retention,row.backend];
    const refs=values.flatMap(point=>point?.sources || []);
    return {policy:names[row.policy], retention:row.retention?.median, retention_n:row.retention?.n,
      backend:row.backend?.median, backend_unit:row.backend?.unit, backend_n:row.backend?.n,
      source:refs.map(s=>s.table+" #"+s.data_row).join(", ")};
  }
  const source=row.sources.map(s=>s.table+" #"+s.data_row).join(", ");
  if (row.end !== undefined) return {window_end:row.end, hit_rate:row.hit_rate, control:row.control, threshold:row.threshold, unit, source};
  return {policy:names[row.policy], capacity:row.capacity, scan:row.scan, unit,
    n:row.n+"/"+row.n_total, median:row.median, q1:row.q1, q3:row.q3, min:row.minimum, max:row.maximum,
    ...(row.proposal ? {LRU:row.baseline?.median, proposal:row.proposal.median, policy_value_unit:row.proposal.unit} : {}),
    ...(row.repeats ? {repeats:row.repeats.map(r=>r.value ?? "Unavailable").join(", ")} : {}), source};
}
function supplementary(chooser) {
  const output=h("div",{class:"stack","aria-live":"polite"});
  const filtersNode=controls();
  let selection={}, sequence=0;
  async function refresh() {
    const id=chooser.current()?.id;
    const serial=++sequence;
    clear(output,element("p",id?"Loading supplementary chart…":"Select a completed evidence bundle.","muted"));
    if (!id) return;
    try {
      const chart=await api(apiURL("/api/visualizations",{id,...selection}));
      if (serial !== sequence) return;
      selection=chart.selected;
      const used=["view","layer","trace"];
      if (!["recovery","tradeoff"].includes(chart.view)) used.push("metric");
      if (["comparison","effects","distribution","recovery","tradeoff"].includes(chart.kind)) used.push("capacity");
      if (["capacity","distribution","recovery","tradeoff"].includes(chart.kind)) used.push("scan");
      if (["heatmap","recovery"].includes(chart.kind)) used.push("policy");
      if (chart.view === "effects") used.push("statistic");
      if (chart.options.repeats?.length) used.push("repeat");
      clear(filtersNode,...used.map(key=>{
        const [label, source]=chartFields[key];
        const options=chart.options[source];
        const choices=Array.isArray(options) ? options.map(value=>[value,
          ["capacity","scan"].includes(key) ? Number(value)*100+"%" : names[value] || value.replaceAll("_"," ")
        ]) : Object.entries(options);
        const node=select(choices,selection[key]);
        node.addEventListener("change",()=>{
          const next={...selection,[key]:node.value};
          const resets={
            layer:["trace","metric","capacity","scan","policy","repeat"], trace:["metric","capacity","scan","policy","repeat"],
            metric:["capacity","scan","policy","repeat"], view:["scan","repeat"], capacity:["repeat"], scan:["repeat"], policy:["repeat"]
          };
          for (const k of resets[key] || []) delete next[k];
          selection=next;
          void refresh();
        });
        return field(label,node);
      }));
      const url=(format,preview)=>apiURL("/api/visualizations/image",{id,...selection,format,...(preview?{preview:1}:{})});
      const obs=chart.observation;
      const observation=obs ? element("p",obs.status==="recovered" ? "Observed recovery at "+obs.end+" post requests." :
        obs.status==="censored" ? "No recovery observed through "+obs.limit+" post requests." : "Recovery estimate unavailable.","muted") : null;
      clear(output,scope([["Evidence",chart.identity.purpose],["Verified runs",chart.identity.verified_runs],
        ["Table check",chart.identity.verification]]),
        h("figure",{class:"supplement-figure"},h("img",{src:url("png",true),alt:chart.title+"; plotted values follow in the table."}),
          h("figcaption",{},chart.explanation)),...(observation ? [observation] : []),
        actions(h("a",{href:url("png",false)},"Download PNG (300 dpi)"),h("a",{href:url("svg",false)},"Download SVG")),
        h("details",{},h("summary",{},"Plotted values and evidence rows"),table(chart.points.map(row=>chartPoint(row,chart.unit))),
          ...Object.keys(chart.identity.inputs).filter(p=>p.endsWith(".csv")).map(p=>fileLink(id,p,p))));
    } catch(e) {
      if (serial !== sequence) return;
      clear(filtersNode);
      clear(output,element("p",e.message,"muted"));
    }
  }
  chooser.select.addEventListener("change",()=>{selection={};void refresh();});
  void refresh();
  return section("Supplementary visualizations",filtersNode,output);
}
async function charts() {
  const chooser=await bundleControl();
  const group=select([["scan_fraction","Scan fraction"],["capacity_fraction","Capacity fraction"],["trace_id","Trace"]]);
  const layer=select(["sim","db"],"db"), metric=select([]), tablePath=select([
    ["evaluation/summary.csv","Repeat summary"],["evaluation/paired_summary.csv","Paired effects"]]);
  const f=filters(["layer","repeat","phase","metric","statistic"]);
  const statistic=select(statisticOptions,"delta"), statControl=field("Paired statistic",statistic);
  const output=h("div",{class:"stack"}), gallery=h("div",{class:"gallery"}), meta=h("div",{});
  async function initialize(){
    const row=chooser.current();if(!row)return;
    statControl.hidden=tablePath.value!=="evaluation/paired_summary.csv";
    const pack=await manifestFor(row.id);
    clear(meta,h("details",{},h("summary",{},bundleLabel(row)+" · provenance"),provenance(row)));
    const files=new Set(pack.files.map(f=>f.path));
    if(!files.has(tablePath.value)) {
      clear(output,element("p","This bundle has no published table for the selected view."));
      clear(metric);return;
    }
    let offset=0, next=true;
    const labels=new Set();
    while(next) {
      const read=await api(evidenceURL("/table",row.id,tablePath.value,{layer:layer.value,count:300,offset}));
      read.rows.forEach(r=>labels.add(r.metric));offset+=300;next=read.more;
    }
    const initial=metric.value||"hit_rate";
    clear(metric,...Array.from(labels).sort((a,b)=>a.localeCompare(b)).map(v=>h("option",{value:v},v)));
    if(labels.has(initial))metric.value=initial;
    clear(gallery,...pack.files.filter(r=>r.path.endsWith(".png")&&r.path.startsWith("figures/")).map(r=>
      h("figure",{},h("img",{src:evidenceURL("/download",row.id,r.path,{view:1}),alt:r.path.split("/").pop(),loading:"lazy"}),
        h("figcaption",{},r.path.split("/").pop(),actions(fileLink(row.id,r.path,"PNG"),
          files.has(r.path.replace(/\.png$/,".svg"))?fileLink(row.id,r.path.replace(/\.png$/,".svg"),"SVG"):null)))));
    await show();
  }
  async function show(){
    const row=chooser.current();if(!row||!metric.value)return;
    const filter={...f.read(),metric:metric.value,layer:layer.value,count:300};
    if(!statControl.hidden)filter.statistic=statistic.value;
    const content=await api(evidenceURL("/table",row.id,tablePath.value,filter));
    const rows=content.rows;
    const column=rows[0]?.median!==undefined?"median":Object.keys(rows[0]||{}).find(k=>/^median/.test(k))||"median";
    const xKey=group.value;
    const labels=[...new Set(rows.map(r=>r[xKey]))].sort((a,b)=>goodNumber(a)&&goodNumber(b)?Number(a)-Number(b):String(a).localeCompare(String(b)));
    const buckets=new Map();
    for(const r of rows.filter(r=>goodNumber(r[column]))) {
      const p=r.policy;
      const key=[p,...["trace_id","scan_fraction","capacity_fraction"].filter(k=>k!==xKey).map(k=>r[k])].join(" · ");
      if(!buckets.has(key))buckets.set(key,{cls:names[p]?p:"baseline",label:key,points:[]});
      buckets.get(key).points.push({x:labels.indexOf(r[xKey]),y:Number(r[column]),label:r[xKey]});
    }
    clear(output,plot([...buckets.values()],rows[0]?.unit||"value",labels),
      actions(fileLink(row.id,tablePath.value,"Export table CSV"),
        act("Open source table",()=>openEvidence(row.id,tablePath.value))),
      element("p",content.more?"Preview of the first 300 matching rows. Use Supplementary visualizations for complete chart slices or Results explorer for pagination.":
        "Values come from the published tables. Hover a point for its value.","muted"),
      table(rows,["layer","trace_id","capacity_fraction","scan_fraction","policy","metric","unit","n",column,"minimum","maximum","iqr","unavailable_reason"]));
  }
  for(const node of [chooser.select,layer,tablePath])node.addEventListener("change",()=>initialize().catch(e=>message(e.message,true)));
  if(chooser.current())await initialize();
  return [intro("06 / Comparative views","Research charts","Compare measured values and inspect the exported figures. SIM modeled reads and DB SELECTs use separate metric identifiers."),
    section("Evidence bundle",field("Bundle",chooser.select),meta),supplementary(chooser),
    section("Original table explorer",controls(field("Layer",layer),field("Statistic table",tablePath),
      field("Compare across",group),field("Metric",metric),statControl),f.node,actions(act("Plot selected data",show,true)),output),
    section("Original figure gallery",gallery)];
}
async function recoveryPage() {
  const chooser=await bundleControl();
  const run=select([]), output=h("div",{class:"stack"}), stats=h("div",{class:"stack"}), extra=h("div",{});
  let runs=[],offset=0;
  async function initialize(){
    const row=chooser.current();if(!row)return;
    const pack=await manifestFor(row.id);
    if(!pack.files.find(r=>r.path==="evaluation/recovery.csv")){
      runs=[];clear(run);clear(output,element("p","This bundle has no published recovery table."));return;
    }
    const response=await api(evidenceURL("/table",row.id,"evaluation/recovery.csv",{count:300,offset}));
    runs=response.rows;
    clear(run,...runs.map((r,i)=>h("option",{value:i},r.run_id)));
    clear(extra,actions(element("span","Recovery rows "+(offset+1)+"–"+(offset+runs.length)),
      offset?act("Previous runs",()=>{offset=Math.max(0,offset-300);return initialize();}):null,
      response.more?act("More runs",()=>{offset+=300;return initialize();}):null));
    if(runs.length)await show();
  }
  async function show(){
    const row=chooser.current(), r=runs[Number(run.value)];if(!r)return;
    const query={layer:r.layer,trace_id:r.trace_id,capacity_fraction:r.capacity_fraction,scan_fraction:r.scan_fraction,
      policy:r.policy,repeat:r.repeat,count:300};
    const windows=(await api(evidenceURL("/table",row.id,"evaluation/phase_windows.csv",query))).rows;
    const phases=(await api(evidenceURL("/table",row.id,"evaluation/phase_metrics.csv",{...query,metric:"hit_rate"}))).rows;
    const names=windows.map(w=>w.end_offset_exclusive);
    const toPoints=k=>windows.flatMap((w,i)=>goodNumber(w[k])?[{x:i,y:Number(w[k]),label:names[i]}]:[]);
    const compute=[
      {label:"Observed",cls:r.policy,points:toPoints("hit_rate"),line:true},
      {label:"Matched clean control",cls:"baseline",points:toPoints("control_hit_rate"),line:true}
    ];
    clear(output,scope([["Outcome",r.status],["Earliest recovery (post requests)",r.recovery_requests],
      ["Censored",r.recovery_censored],["Limit",r.censor_limit],["Threshold",r.recovery_threshold],
      ["Consecutive windows",r.recovery_consecutive_windows],["Control scenario",r.matched_control_scenario_id]]),
      element("h3","Phase hit rates"),table(phases),element("h3","Post-scan recovery windows"),
      plot(compute,"Hit rate (fraction)",names),table(windows,["window_index","end_offset_exclusive","hit_rate","control_hit_rate","qualifies","recovery_status"]),
      actions(act("Open treatment",()=>openEvidence(row.id,r.raw_path)),act("Open matched control",()=>openEvidence(row.id,r.control_path))));
  }
  const summary=select(resultTables.filter(([,n])=>/summary|Pair/.test(n)));
  const statFilters=filters(["repeat","phase"]);
  async function loadStats(){
    const row=chooser.current();if(!row)return;
    const d=await api(evidenceURL("/table",row.id,summary.value,{...statFilters.read(),count:100}));
    clear(stats,table(d.rows),fileLink(row.id,summary.value,"Export complete CSV"));
  }
  chooser.select.addEventListener("change",()=>{offset=0;initialize().catch(e=>message(e.message,true));});
  if(chooser.current())await initialize();
  return [intro("07 / Recovery and paired effects","Recovery & statistics","Compare each polluted run with its matched zero-pollution control. A pilot fit has one repeat, and no significance test is implied."),
    section("Recovery trace",field("Bundle",chooser.select),field("Run",run),extra,actions(act("Show recovery",show,true)),output),
    section("Existing statistical tables",element("p","IQR is Q3 minus Q1. Paired effects compare policies with the same condition and repeat. Absolute changes retain the metric unit, while relative effects use the baseline denominator and proportion differences may use percentage points."),
      field("Statistics export",summary),statFilters.node,actions(act("Read statistics",loadStats)),stats)];
}
async function verification() {
  const chooser=await bundleControl(), level=select([["raw","Raw inspection"],["completed","Completed evaluation"],["official","Official publication"]],"completed");
  const meta=h("div",{class:"stack"});
  async function show(){
    const row=chooser.current();if(!row)return;
    const pack=await manifestFor(row.id), known=pack.files.map(x=>x.path);
    clear(meta,provenance(row),scope([["Execution receipt",known.includes("manifests/execution.json")?"Present":"Unavailable"],
      ["Evaluation receipt",known.includes("manifests/evaluation.json")?"Present":"Unavailable"],["Listed artifacts",known.length]]),
      actions(...["manifests/evaluation.json","verification.json","claims.csv"].filter(p=>known.includes(p)).map(p=>act("Inspect "+p,()=>openEvidence(row.id,p)))));
  }
  chooser.select.addEventListener("change",()=>show().catch(e=>message(e.message,true)));
  await show();
  return [intro("08 / Read-only validation","Evidence verification","Run the same verifier used by the CLI. An official-scope failure on a development pilot is expected."),
    section("Select verification scope",field("Bundle",chooser.select),meta,field("Scope",level),
      element("p","Raw checks source evidence and coverage. Completed adds receipt, claims, tables and figure integrity. Official requires official purpose and the complete core matrix."),
      actions(jobAction("Run verifier","verify",()=>({bundle:chooser.select.value,scope:level.value})))),
    section("Verifier job & exit",jobMonitor())];
}
async function evidence() {
  const chooser=await bundleControl(), query=input(), files=select([]), holder=h("div",{class:"stack"}), links=h("div",{class:"actions"});
  let inventory=[],offset=0;
  function updateList(){
    const active=files.value || evidenceFile, filter=query.value.toLowerCase();
    const known=inventory.filter(r=>r.path.toLowerCase().includes(filter));
    const list=known.slice(0,500);
    if(active && !list.some(r=>r.path===active) && known.some(r=>r.path===active))list.unshift(known.find(r=>r.path===active));
    clear(files,...list.map(r=>h("option",{value:r.path},r.path+" · "+r.bytes.toLocaleString()+" B")));
    if(list.find(r=>r.path===active))files.value=active;
  }
  async function initialize(){
    const row=chooser.current();if(!row)return;
    inventory=(await manifestFor(row.id)).files;
    query.value="";updateList();
    if(evidenceFile && inventory.find(r=>r.path===evidenceFile)){
      files.value=evidenceFile;await inspect();
    }
  }
  async function inspect(){
    const row=chooser.current(), p=files.value;if(!row||!p)return;
    evidenceFile=p;
    clear(links,fileLink(row.id,p,"Download original"));
    if(/\.(png|svg)$/.test(p)){
      clear(holder,p.endsWith(".png")?h("img",{src:evidenceURL("/download",row.id,p,{view:1}),alt:p,class:"plot"}):
        element("p","Download the SVG to view it safely."));
      return;
    }
    const {rows}=await api(evidenceURL("/sample",row.id,p,{offset,count:40}));
    clear(holder,element("p",Array.isArray(rows)?"Records "+(offset+1)+"–"+(offset+rows.length):
      "Text preview · up to 64 Ki characters. Download for the complete artifact.","muted"),
      Array.isArray(rows)?table(rows):json(rows));
    if(Array.isArray(rows) && p.endsWith("claims.csv") && rows.length){
      const claim=select(rows.map((r,i)=>[i,r.claim_id+" · "+r.metric]));
      holder.append(field("Claims lineage",claim),act("Inspect claim sources",()=>{
        const r=rows[Number(claim.value)];
        const sources=JSON.parse(r.source_artifact_paths||"[]");
        const valid=sources.filter(path=>inventory.some(f=>f.path===path));
        clear(links,fileLink(row.id,p,"Download claims CSV"),...valid.map(path=>act(path,()=>openEvidence(row.id,path))));
      }));
    }
  }
  query.addEventListener("input",updateList);
  files.addEventListener("change",()=>{offset=0;});
  chooser.select.addEventListener("change",()=>{offset=0;clear(holder);clear(links);initialize().catch(e=>message(e.message,true));});
  await initialize();
  return [intro("09 / Provenance and exports","Evidence & export","Read artifacts in place. Large record sets are read in bounded pages, and original files are available for download."),
    section("Artifact inventory",field("Bundle",chooser.select),field("Filter path · up to 500 matches",query),field("Artifact",files),
      actions(act("Inspect artifact",()=>{offset=0;return inspect();},true),
        act("Previous records",()=>{offset=Math.max(0,offset-40);return inspect();}),
        act("Next records",()=>{offset+=40;return inspect();})),links,holder)];
}
const script=[
  ["Introduce cache pollution","Explain how one-time keys can displace reusable keys and increase future misses.","overview"],
  ["Run the original fixture","Load the 10-request fixture. Advance through warmup, scan and post-scan.","playground","original"],
  ["Compare LRU and Two-hit","Use side-by-side playback and inspect admissions, evictions and ghost entries.","playground","original"],
  ["Check the counterexample","Replay aabbaabb with 2,200 logical bytes. Preserve the adverse Two-hit result.","playground","counterexample"],
  ["Start the actual database demo","Start and seed the owned services. Compare repeated requests and SQL counters.","live"],
  ["Open the complete matrix","Run the official dry-run. Show all 380 planned runs and the disabled launch control.","runner"],
  ["Show measured charts","Select a verified pilot and identify its one-repeat development scope.","charts"],
  ["Trace claims and verify","Read the evidence, verify the completed bundle, then try official scope on the same pilot.","verification"]
];
let guideStep=0;
async function guide(){
  const content=h("div",{class:"stack"});
  function draw(){
    const [title,body,page,preset]=script[guideStep];
    clear(content,element("p","Step "+(guideStep+1)+" / "+script.length,"smallcaps"),element("h2",title),element("p",body),
      actions(act("Open demonstration",()=>{if(preset)demoPreset=preset;location.hash=page;})));
  }
  draw();
  return [intro("10 / Present the research","Seminar guide","An eight-step sequence from fixture to actual PostgreSQL and verified evidence. Pilot data retain their development label."),
    section("Guided walkthrough",content,actions(act("Previous",()=>{guideStep=Math.max(0,guideStep-1);draw();}),
      act("Next",()=>{guideStep=Math.min(script.length-1,guideStep+1);draw();},true),
      act("Reset demo",()=>{guideStep=0;demoPreset="original";draw();})))];
}
const renderers={overview,playground:playgroundPage,live:livePage,dataset:datasetPage,runner,results,charts,
  recovery:recoveryPage,verification,evidence,guide};
async function render(){
  const id=location.hash.slice(1)||"overview";
  if(id==="content")return;
  const valid=Object.hasOwn(renderers,id)?id:"overview";
  const current=++revision;
  clearInterval(tick); clearInterval(playTimer); message("");
  document.querySelector("#crumb").textContent="Research / "+pages.find(p=>p[0]===valid)[1];
  document.querySelectorAll("#navigation a").forEach(a=>{
    if(a.hash==="#"+valid)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
  });
  clear(main,element("p","Loading view…","muted"));
  try {
    const nodes=await renderers[valid]();
    if(current===revision)clear(main,nodes);
  } catch(e) {
    if(current===revision)clear(main,intro("Local workspace","Unable to load this view",e.message),act("Retry",render));
  }
}
const clear = (node, ...children) => node.replaceChildren(...children.flat());
const element = (tag,text,cls) => h(tag,{class:cls || ""},text);
const apiURL = (path, params = {}) => path + "?" + new URLSearchParams(params);
async function api(path, args) {
  const response = await fetch(path, args === undefined ? {} : {
    method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(args)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}
function message(text = "", error = false) {
  flash.textContent = text;
  flash.classList.toggle("error",error);
}
function act(label, callback, primary=false) {
  return h("button",{type:"button",class:primary?"primary":"",onclick:async event=>{
    const b=event.currentTarget;
    b.disabled=true;
    message("Working…");
    try { await callback(); if (flash.textContent === "Working…") message(""); }
    catch(e) { message(e.message,true); }
    finally { b.disabled=false; }
  }},label);
}
const route = (id,text) => h("a",{href:"#"+id},text);
const section = (name,...children) => h("section",{class:"section"},element("h2",name),...children);
const actions = (...children) => h("div",{class:"actions"},...children);
const controls = (...children) => h("div",{class:"controls"},...children);
const field = (title,node,extra="") => h("label",{class:extra}, title,node);
const input = (v="",type="text",extra={}) => h("input",{value:v,type,...extra});
const json = value => element("pre",typeof value==="string"?value:JSON.stringify(value,null,2));
function select(options,value) {
  const node=h("select",{},options.map(o=>Array.isArray(o)?h("option",{value:o[0]},o[1]):h("option",{value:o},o)));
  if(value!==undefined) node.value=value;
  return node;
}
function table(rows, columns) {
  if(!rows.length) return element("p","No records for this view. Choose another filter or load a bundle with those measurements.","muted");
  const cols=columns || Object.keys(rows[0]);
  return h("div",{class:"scroller",tabindex:"0"},h("table",{},
    h("thead",{},h("tr",{},cols.map(c=>h("th",{scope:"col"},c)))),
    h("tbody",{},rows.map(r=>h("tr",{},cols.map(c=>h("td",{},fmt(r[c]))))))));
}
function scope(rows) {
  return h("div",{class:"scope"},rows.map(([key,value])=>h("div",{},element("span",key,"muted"),element("strong",fmt(value)))));
}
function intro(kicker,title,description) {
  return h("div",{class:"intro"},element("p",kicker,"smallcaps"),element("h1",title),element("p",description,"muted"));
}
function info(value) {
  return scope(Object.entries(value).filter(([,v])=>typeof v!=="object" || v===null));
}
function jobAction(label,operation,extra) {
  return act(label,async()=>{
    const {id}=await api("/api/job",{operation,...(extra?extra():{})});
    message("Job accepted · "+id);
    if(!["#runner","#verification"].includes(location.hash)) location.hash="runner";
  });
}
function bundleLabel(row) {
  if(row.purpose==="official") return "Official candidate · verify before use";
  if(row.profile==="fixture") return row.purpose;
  return ["pilot","development"].includes(row.purpose) ?
    "DEVELOPMENT · "+row.purpose : "Historical QA · "+row.purpose;
}
async function bundleControl() {
  const items=await api("/api/bundles");
  if(!items.length) return {items, select:select([["","No bundles available"]]), current:()=>null};
  const preferred=items.find(r=>r.id===selectedBundle) || items.find(r=>r.name==="final-pilot") || items[0];
  selectedBundle=preferred.id;
  const node=select(items.map(r=>[r.id,r.name+" · "+bundleLabel(r)]),selectedBundle);
  node.addEventListener("change",()=>{selectedBundle=node.value;evidenceFile=null;});
  return {items,select:node,current:()=>items.find(r=>r.id===node.value)};
}
const evidenceURL = (route,id,file,extra={}) => apiURL("/api/evidence"+route,{id,file,...extra});
const fileLink = (id,file,label="Download",view=false) => h("a",{href:evidenceURL("/download",id,file,view?{view:1}:{}),
  target:view?"_blank":null,rel:view?"noopener":null},label);
function openEvidence(id,file) {
  selectedBundle=id;
  evidenceFile=file;
  if(location.hash==="#evidence") {
    render().catch(e=>message(e.message,true));
  } else {
    location.hash="evidence";
  }
}
async function overview() {
  const output = element("div","Checking the local environment…","muted");
  const linked = element("div","Reading result inventory…","muted");
  const hero=h("section",{class:"hero"},h("div",{class:"intro"},
    element("p","Research workspace · F2.2","smallcaps"),element("h1","Can caching more make your database slower?"),
    element("p","Follow a request from cache admission to PostgreSQL, then inspect the evidence behind each result.","muted"),
    actions(h("a",{href:"#playground",class:"primary-link"},"Open the cache playground"),route("guide","Start guided demo"))),
    scope([["Official scope","Planned"],["Simulator runs","360"],["PostgreSQL runs","20"],
      ["Repeats per condition","5"],["Request decisions","21,840,000"]]));
  const arch=section("From trace to evidence",h("div",{class:"pipeline"},
    [["01","Pinned Twitter traces"],["02","Phased workload"],["03","Policy · SIM / HTTP + SQL"],["04","Verification & figures"]]
    .map(([n,t])=>h("span",{},element("b",n,"smallcaps"),t))),
    element("p","A large batch of one-time keys can evict reusable items. Two-hit admission reserves part of the logical budget for recording first touches. Whether that improves reads, hit rate or recovery depends on the workload."));
  const policy=section("Cache policies",scope([["LRU","Evict the least recently used resident"],["Two-hit","Admit after the second touch when feasible"],["LFU","Evict the least frequently used resident"]]));
  const env=section("Environment & source",output,act("Check environment",async()=>clear(output,info(await api("/api/status?probe=1")))));
  const data=section("Dataset",element("p","Cluster052 and cluster017 are pinned to checked Twitter trace prefixes."),
    actions(route("dataset","Inspect hashes and workloads"),h("a",{href:"https://github.com/twitter/cache-trace",rel:"noopener"},"Twitter cache-trace")));
  const results=section("Available evidence",linked,element("p","Official execution is handled separately. Pilot and smoke bundles are labeled by purpose.","muted"));
  api("/api/status?probe=1").then(d=>{clear(output,info(d)); document.querySelector("#release-short").textContent=d.release+" · "+d.sha.slice(0,7);}).catch(e=>clear(output,e.message));
  api("/api/bundles").then(r=>clear(linked,r.length?table(r.map(b=>({Bundle:b.name,Scope:bundleLabel(b),Runs:b.planned}))):"Prepare or import an evidence bundle in Results explorer.")).catch(e=>clear(linked,e.message));
  return [hero,arch,h("div",{class:"columns"},policy,env),h("div",{class:"columns"},data,results)];
}
async function playgroundPage() {
  const preset=select([["original","Original 10-request fixture"],["counterexample","Counterexample · aabbaabb"],
    ["hot","Repeated hot keys"],["scan","One-time scan"],["cardinality","High cardinality"]],demoPreset);
  const seq=h("textarea",{rows:3});
  const budget=input(2500,"number",{min:1,max:1048576});
  const size=input(1024,"number",{min:1,max:16384});
  const rate=select([["1300","Slow"],["650","Normal"],["260","Fast"]],"650");
  const checks=Object.entries(names).map(([p,n])=>[p,h("input",{type:"checkbox",checked:p!=="lfu_all"}),n]);
  const output=h("div",{class:"stack"}), timeline=h("div",{class:"sequence"}), step=element("p","Ready","status-text");
  let record=null,index=0;
  const pause=()=>{clearInterval(playTimer);playTimer=null;};
  function draw() {
    clear(timeline,record?record.steps.map((s,i)=>h("button",{type:"button",class:"token",
      title:s.key,"aria-current":i+1===index?"step":null,onclick:()=>{pause();index=i+1;draw();}},s.key)):[]);
    if(!record || !index){step.textContent="Step 0 · empty cache";clear(output);return;}
    const row=record.steps[index-1];
    step.textContent="Request "+index+" of "+record.steps.length+" · "+row.key;
    clear(output,h("div",{class:"columns triple"},Object.entries(row.policies).map(([policy,s])=>h("div",{class:"policy"},
      h("h3",{class:"policy-name "+policy},names[policy]+" · "+(s.hit?"HIT":"MISS")),
      scope([["Resident keys",s.resident_keys],["LRU → MRU",s.resident_order],["LFU groups",s.frequency_groups],
        ["Ghost keys",s.ghost_keys],["Admissions",s.admissions],["Rejections",s.admission_rejects],
        ["Evictions",s.evictions],["Logical bytes",s.resident_bytes+s.ghost_bytes],["Modeled backend reads",s.misses]])))));
  }
  async function build() {
    pause();
    record=await api("/api/playground",{sequence:seq.value,budget:Number(budget.value),size:Number(size.value),
      policies:checks.filter(([,el])=>el.checked).map(([p])=>p)});
    index=0;draw();
  }
  async function load() {
    const data=await api(apiURL("/api/preset",{name:preset.value}));
    seq.value=data.sequence;budget.value=data.budget;size.value=data.size; await build();
  }
  preset.addEventListener("change",()=>load().catch(e=>message(e.message,true)));
  await load();
  return [intro("01 / Policy sandbox","Cache playground","Run the original policies one request at a time. Custom settings apply only to this exploratory replay."),
    section("Replay setup",controls(field("Preset",preset),field("Logical budget (bytes)",budget),field("Payload (bytes)",size),
      field("Request keys · whitespace separated",seq,"span-all")),
    h("div",{class:"checks"},checks.map(([,c,n])=>field(n,c))),actions(act("Apply settings",build,true))),
    section("Request timeline",timeline,step,actions(act("Previous step",()=>{pause();index=Math.max(0,index-1);draw();}),
      act("Next request",()=>{pause();index=Math.min(record.steps.length,index+1);draw();},true),
      act("Play",()=>{pause();if(index===record.steps.length)index=0;playTimer=setInterval(()=>{
        index++;draw();if(index===record.steps.length)pause();
      },Number(rate.value));}),act("Pause",pause),act("Reset",()=>{pause();index=0;draw();}),field("Playback speed",rate)),output)];
}
async function livePage() {
  const output=h("div",{class:"stack"});
  const policy=select(Object.entries(names),"lru_all"), budget=input(2500,"number",{min:1,max:1048576});
  const seq=input("a a a"), key=input("a"), repeat=input(3,"number",{min:1,max:20});
  const invoke=(label,action,params=()=>({}))=>act(label,async()=>{
    const d=await api("/api/live",{action,...params()});
    if(d.responses) clear(output,table(d.responses.map(r=>({Request:r.method+" "+r.url,Status:r.status,
      Cache:r.headers["x-cache"],"Latency (ms)":r.elapsed_ms.toFixed(3),Bytes:r.bytes,"Payload SHA256":r.sha256,
      Headers:r.headers,Body:r.data}))),element("h3","Service statistics"),json(d.stats));
    else clear(output,json(d));
  },action==="start"||action==="request");
  return [intro("02 / Live demonstration","HTTP & PostgreSQL lab","Start a local service and compare how real SELECT counters change across repeated accesses."),
    section("Isolated demo services",actions(invoke("Check Docker & DB","check"),invoke("Start demo","start"),
      invoke("Stop owned services","stop"),invoke("Prepare database","prepare"),invoke("Seed demo keys","seed"),
      invoke("Inspect available keys","keys"),invoke("Check database health","health"))),
    section("Guided comparison",element("p","Start and seed. Reset to LRU, then request a a a. Reset to Two-hit and repeat. The response headers and statistics show the actual SQL attempts and successes."),
      controls(field("Policy",policy),field("Logical budget (bytes)",budget)),
      actions(invoke("Reset cache","reset",()=>({policy:policy.value,budget:Number(budget.value)})),invoke("Refresh statistics","stats")),
      controls(field("Key",key),field("Repeat count",repeat),field("Small replay sequence",seq)),
      actions(invoke("Send one request","one",()=>({key:key.value})),
        invoke("Send repeated requests","repeat",()=>({key:key.value,count:Number(repeat.value)})),
        invoke("Replay sequence","request",()=>({sequence:seq.value})))),
    section("Latest actual response",output)];
}
async function datasetPage() {
  const data=await api("/api/dataset"), desc=data.descriptors;
  const scenario=select(desc.map(d=>d.scenario_id)), holder=h("div",{class:"stack"});
  let offset=0;
  async function inspect(compare=false) {
    const load=(id)=>api(apiURL("/api/workload",{id,offset}));
    const a=await load(scenario.value);
    const control=compare?await load(scenario.value.slice(0,-2)+"00"):null;
    clear(holder,h("div",{class:"phase-bar"},Object.entries(a.descriptor.phase_lengths).map(([p,n])=>element("span",p+" · "+n))),
      element("h3","Descriptor"),json(a.descriptor),element("h3","Workload rows · "+(offset+1)+"–"+(offset+a.rows.length)),table(a.rows),
      ...(control?[element("h3","Matched clean control"),table(control.rows)]:[]));
  }
  return [intro("03 / Input provenance","Dataset & workloads","Inspect the pinned prefixes, verified inputs and phase boundaries. Dashboard preparation writes to its own workspace."),
    section("Verified reference",element("p","Input view: "+data.input_root),
      actions(h("a",{href:"https://github.com/twitter/cache-trace/tree/1c503676d6972d4394a360e09162149a6c00f516",rel:"noopener"},"Pinned Twitter source")),
      table(Object.entries(data.audit.raw).map(([trace,r])=>({trace,...r}))),
      table(Object.entries(data.audit.p02).map(([slice,r])=>({slice,...r.actual,matched:r.matched}))),
      actions(jobAction("Prepare & generate workloads online","prepare"),jobAction("Prepare offline from local cache","offline"),jobAction("Verify dashboard inputs","inputs"))),
    section("Workload browser",field("Scenario",scenario),actions(
      act("Inspect workload",()=>{offset=0;return inspect();},true),
      act("Compare matched clean workload",()=>{offset=0;return inspect(true);}),
      act("Previous rows",()=>{offset=Math.max(0,offset-25);return inspect();}),
      act("Next rows",()=>{offset+=25;return inspect();})),holder)];
}
function jobMonitor() {
  const root=h("div",{class:"stack"});
  const logs=h("pre",{},"No job logs yet.");
  const selectJob=select([["","No jobs this session"]]);
  const details=h("div",{class:"stack"});
  let latest=[];
  const cancel=act("Request safe cancellation",async()=>{
    await api("/api/cancel",{id:selectJob.value});message("Cancellation requested. Waiting for process exit.");
  });
  cancel.hidden=true;
  const download=h("a",{},"Download full log");
  download.hidden=true;
  const artifact=h("a",{},"Download job output");
  artifact.hidden=true;
  const inspectBundle=act("Open job results",async()=>{
    const row=latest.find(x=>x.id===selectJob.value);
    const match=(await api("/api/bundles")).find(b=>b.path===row?.output);
    if(!match)throw new Error("No complete or partial results bundle is available at the job output.");
    selectedBundle=match.id;location.hash="results";
  });
  inspectBundle.hidden=true;
  function draw() {
    const row=latest.find(x=>x.id===selectJob.value);
    cancel.hidden=!row?.cancellable;
    download.hidden=!row;
    const hasArtifact=row?.state==="passed" && ["dry-run","inputs"].includes(row.operation);
    const hasBundle=row?.ended && ["smoke","pilot","development"].includes(row.operation);
    artifact.hidden=!hasArtifact;
    inspectBundle.hidden=!hasBundle;
    if(!row)return;
    download.href=apiURL("/api/job-log",{id:row.id});
    artifact.href=apiURL("/api/job-artifact",{id:row.id});
    clear(details,info({operation:row.operation,state:row.state,exit:row.exit,project:row.project,output:row.output,progress:row.expected?row.completed+" / "+row.expected:
      ["running","queued"].includes(row.state)?"Indeterminate":"Finished",...row.plan}));
    const lines=row.logs.join("\n")||"Waiting for process output.";
    if(logs.textContent!==lines){logs.textContent=lines;logs.scrollTop=logs.scrollHeight;}
  }
  selectJob.addEventListener("change",draw);
  async function refresh(){
    const jobs=await api("/api/jobs");
    const current=selectJob.value, newTop=jobs[0]?.id!==latest[0]?.id;
    latest=jobs;
    if(jobs.length) {
      clear(selectJob,...jobs.map(j=>h("option",{value:j.id},j.operation+" · "+j.state+" · "+j.id)));
      selectJob.value=newTop?jobs[0].id:current||jobs[0].id;
      draw();
    }
  }
  refresh().catch(e=>message(e.message,true));
  tick=setInterval(()=>refresh().catch(e=>message(e.message,true)),1400);
  root.append(field("Job history",selectJob),details,actions(cancel,download,artifact,inspectBundle),logs);
  return root;
}
async function runner() {
  return [intro("04 / Development execution","Experiment runner","Execute real development jobs against an isolated copy of the frozen source."),
    section("Available experiments",actions(jobAction("Run fixture smoke","smoke"),jobAction("Run eight-run QA pilot","pilot"),
      jobAction("Run two-run development","development"),jobAction("Dry-run official matrix","dry-run")),
      scope([["SIM runs","360"],["DB runs","20"],["Repeats","5"],["Total runs","380"],["Request decisions","21,840,000"],
        ["Official launch","Disabled · pending publication confirmation"]])),
    section("Jobs & logs",jobMonitor())];
}
const resultTables=[
  ["evaluation/summary.csv","Summary · median & spread"],["evaluation/per_run_metrics.csv","Per-run metrics"],
  ["evaluation/phase_metrics.csv","Phase metrics"],["evaluation/phase_windows.csv","Recovery windows"],
  ["evaluation/recovery.csv","Per-run recovery"],["evaluation/recovery_summary.csv","Recovery summaries"],
  ["evaluation/paired_comparisons.csv","Paired comparisons"],["evaluation/paired_summary.csv","Paired summaries"],
  ["claims.csv","Claims"],["summary.csv","Root summary"],["phase_windows.csv","Root windows"]
];
const statisticOptions=[["delta","Absolute delta"],["percentage_points","Percentage points"],
    ["relative_change_pct","Relative change (%)"],["reduction_pct","Reduction (%)"]];
const filterNames={layer:"Layer",trace_id:"Trace",policy:"Policy",capacity_fraction:"Capacity fraction",
  scan_fraction:"Scan fraction",repeat:"Repeat",phase:"Phase",metric:"Metric identifier",statistic:"Paired statistic"};
function filters(exclusions=[]) {
  const known={layer:[["","All"],"sim","db"],trace_id:[["","All"],"cluster052","cluster017"],
    policy:[["","All"],...Object.entries(names)],capacity_fraction:[["","All"],"0.01","0.05","0.1"],
    scan_fraction:[["","All"],"0","0.1","0.25","0.5"],repeat:[["","All"],"1","2","3","4","5"],
    phase:[["","All"],"warmup","pre","scan","post"],statistic:[["","All"],...statisticOptions]};
  const fields=Object.entries(filterNames).filter(([k])=>!exclusions.includes(k))
    .map(([k,n])=>[k,n,known[k]?select(known[k]):input()]);
  return {node:controls(...fields.map(([,n,v])=>field(n,v))),read:()=>Object.fromEntries(
    fields.filter(([, ,v])=>v.value).map(([k, ,v])=>[k,v.value]))};
}
async function manifestFor(id) {
  return api(apiURL("/api/evidence",{id}));
}
function provenance(row) {
  return row?scope([["Scope",bundleLabel(row)],["Source SHA",row.source],["Machine session",row.machine],
    ["Created",row.created],["Planned",row.planned],["Repeats",row.repeats?.join(", ")] ]):
    element("p","Copy a complete bundle under results/ or the configured official staging directory, then rescan.");
}
async function results() {
  const chooser=await bundleControl();
  const files=select([]), f=filters(), body=h("div",{class:"stack"}), meta=h("div",{}); let offset=0, more=false;
  async function load() {
    const row=chooser.current();
    if(!row)return;
    const pack=await manifestFor(row.id);
    const has=file=>pack.files.some(x=>x.path===file);
    const variants=resultTables.filter(([file])=>has(file));
    clear(files,...variants.map(([p,n])=>h("option",{value:p},n)));
    clear(meta,provenance(row),element("p","Execution receipts: "+pack.files.filter(r=>/^manifests\/run_\d+\.json$/.test(r.path)).length),
      element("p","Recorded verification: "+fmt(pack.bundle.recorded_verification)),
      has("verification.json")?act("Read recorded verification",async()=>clear(body,json((await api(evidenceURL("/sample",row.id,"verification.json"))).rows))):null);
    offset=0;
    if(variants.length) await show();
    else if(has("smoke.json")||has("smoke.failed.json")) clear(body,
      json((await api(evidenceURL("/sample",row.id,has("smoke.json")?"smoke.json":"smoke.failed.json"))).rows));
    else clear(body,element("p","This bundle has no published tables. Open its raw inventory in Evidence & export."));
  }
  async function show() {
    const row=chooser.current();if(!row||!files.value)return;
    const data=await api(evidenceURL("/table",row.id,files.value,{...f.read(),offset,count:40}));
    more=data.more;
    clear(body,actions(fileLink(row.id,files.value,"Download CSV"),element("span","Page starts at row "+(offset+1))),
      table(data.rows));
  }
  chooser.select.addEventListener("change",()=>load().catch(e=>message(e.message,true)));
  if(chooser.current())await load();
  return [intro("05 / Measurements","Results explorer","Inspect one bundle at a time. Scope and source stay visible so pilot and official results cannot be confused."),
    section("Evidence bundle",field("Bundle",chooser.select),actions(act("Rescan available bundles",render),route("evidence","Open artifact inventory")),
      element("p","Import by placing a complete bundle under results/ or data/s7-development/official-staging/. Rescan reads it in place.","muted"),meta),
    section("Scientific tables",field("Table",files),f.node,actions(act("Apply filters",()=>{offset=0;return show();},true),
      act("Previous page",()=>{offset=Math.max(0,offset-40);return show();}),act("Next page",()=>{if(more)offset+=40;return show();})),body)];
}

const nav=document.querySelector("#navigation");
let group="";
pages.forEach(([id,title,category],i)=>{
  if(group!==category){nav.append(element("div",category,"smallcaps nav-group"));group=category;}
  nav.append(h("a",{href:"#"+id},element("span",String(i).padStart(2,"0"),"nav-number"),title));
});
document.querySelector("#presentation-toggle").addEventListener("click",e=>{
  const enabled=document.body.classList.toggle("present");
  e.currentTarget.textContent=enabled?"Standard layout":"Large type";
  e.currentTarget.setAttribute("aria-pressed",String(enabled));
});
window.addEventListener("hashchange",()=>{
  render().catch(e=>message(e.message,true));
  window.scrollTo(0,0);
});
render().catch(e=>message(e.message,true));
