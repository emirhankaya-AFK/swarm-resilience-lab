'use strict';
const $=id=>document.getElementById(id);let data=null,s=null,r=null,timer=null,loadId=0;
const colors=['#5ee5d0','#60a5fa','#f6ce66','#c4a5ff','#f999bd','#89db86','#f9ad7c','#b5d4f5'];
function validate(d){
  if(d?.schema_version!==1||!Array.isArray(d.scenarios)||!d.scenarios.length||d.scenarios.length>100)throw Error('Unsupported experiment file.');
  const int=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
  for(const a of d.scenarios){
    const g=a.grid;
    if(typeof a.name!=='string'||a.name.length>120||!g||!int(g.width,1,100)||!int(g.height,1,100))throw Error('Invalid scenario.');
    const cell=p=>Array.isArray(p)&&p.length===2&&int(p[0],0,g.width-1)&&int(p[1],0,g.height-1);
    if(!Array.isArray(g.walls)||g.walls.length>10000||!g.walls.every(cell)||!Array.isArray(a.tasks)||!a.tasks.length||a.tasks.length>8||!a.tasks.every(cell)||!Array.isArray(a.reports)||!a.reports.length||a.reports.length>3)throw Error('Invalid map or policies.');
    const walls=new Set(g.walls.map(String));
    for(const b of a.reports){
      if(!['cbs','priority','stop'].includes(b.policy)||typeof b.status!=='string'||b.status.length>80||!int(b.total,1,8)||b.total!==a.tasks.length||!int(b.completed,0,b.total)||!int(b.ticks,0,1500)||!Number.isFinite(b.energy_used)||b.energy_used<0||!Array.isArray(b.trace)||b.trace.length!==b.ticks+1||!Array.isArray(b.events)||b.events.length>100)throw Error('Invalid report.');
      for(const f of b.trace){
        if(!Array.isArray(f.positions)||f.positions.length!==b.total||!f.positions.every(p=>cell(p)&&!walls.has(String(p)))||new Set(f.positions.map(String)).size!==b.total||!Array.isArray(f.energy)||f.energy.length!==b.total||!f.energy.every(e=>Number.isFinite(e)&&e>=10)||!(f.failed===null||int(f.failed,0,b.total-1))||!Array.isArray(f.completed)||!f.completed.every(n=>int(n,0,b.total-1)))throw Error('Invalid trace.');
      }
      for(let t=1;t<b.trace.length;t++){const a=b.trace[t-1],c=b.trace[t];if(a.failed!==null&&c.failed!==a.failed)throw Error('Invalid fault transition');if(a.completed.some(j=>!c.completed.includes(j)))throw Error('Invalid completion transition');for(let i=0;i<b.total;i++){const p=a.positions[i],q=c.positions[i],m=Math.abs(p[0]-q[0])+Math.abs(p[1]-q[1]);if(m>1||a.energy[i]-c.energy[i]!== (a.failed===i?0:m?10:1)||a.failed===i&&m)throw Error('Invalid movement or energy transition');for(let j=i+1;j<b.total;j++)if(String(p)===String(c.positions[j])&&String(a.positions[j])===String(q))throw Error('Edge swap');}}
      if(b.completed!==new Set(b.trace.at(-1).completed).size||b.energy_used!==b.trace[0].energy.reduce((n,e,i)=>n+e-b.trace.at(-1).energy[i],0))throw Error('Invalid report accounting');
      for(const e of b.events)if(!int(e.tick,0,b.ticks)||typeof e.type!=='string'||e.type.length>80||!int(e.robot,0,b.total-1))throw Error('Invalid event.');
    }
  }
  return d;
}
function options(el,values){el.replaceChildren(...values.map((v,i)=>{const o=document.createElement('option');o.value=i;o.textContent=v;return o;}));}
function stop(){if(timer!==null)clearInterval(timer);timer=null;$('play').textContent='Play';}
function draw(){
  if(!r)return;const t=Number($('time').value),f=r.trace[t],g=s.grid,c=$('map'),dpr=Math.min(devicePixelRatio||1,2),w=c.clientWidth,h=c.clientHeight;if(w<=16||h<=16)return;c.width=w*dpr;c.height=h*dpr;const ctx=c.getContext('2d');ctx.scale(dpr,dpr);const size=Math.min((w-16)/g.width,(h-16)/g.height),ox=(w-g.width*size)/2,oy=(h-g.height*size)/2;
  for(let y=0;y<g.height;y++)for(let x=0;x<g.width;x++){ctx.strokeStyle='#2e4158';ctx.strokeRect(ox+x*size,oy+y*size,size,size);}
  for(const [x,y] of g.walls){ctx.fillStyle='#4e617b';ctx.fillRect(ox+x*size+1,oy+y*size+1,Math.max(0,size-2),Math.max(0,size-2));}
  ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold '+Math.max(8,Math.min(14,size*.24))+'px system-ui';
  s.tasks.forEach(([x,y],i)=>{ctx.fillStyle=f.completed.includes(i)?'#327b60':'#d0b36b';ctx.fillRect(ox+x*size+size*.13,oy+y*size+size*.13,size*.74,size*.74);ctx.fillStyle='#0e1d2d';ctx.fillText('T'+(i+1),ox+(x+.5)*size,oy+(y+.5)*size);});
  f.positions.forEach(([x,y],i)=>{ctx.fillStyle=f.failed===i?'#ff727e':colors[i];ctx.beginPath();ctx.arc(ox+(x+.5)*size,oy+(y+.5)*size,size*.32,0,Math.PI*2);ctx.fill();ctx.fillStyle='#112032';ctx.fillText('R'+(i+1),ox+(x+.5)*size,oy+(y+.5)*size);});
  $('tick').textContent=t+' / '+r.ticks;
  $('robots').replaceChildren(...f.positions.map(([x,y],i)=>{const p=document.createElement('p');p.textContent='R'+(i+1)+' · '+(f.failed===i?'STOPPED':'ACTIVE')+' · ('+x+', '+y+') · '+f.energy[i]+' energy';return p;}));
  $('events').replaceChildren(...r.events.filter(e=>e.tick<=t).map(e=>{const li=document.createElement('li');li.textContent='Tick '+e.tick+': '+e.type.replaceAll('_',' ')+' · R'+(e.robot+1);return li;}));
}
function selectReport(){stop();r=s.reports[Number($('policy').value)];$('time').max=r.ticks;$('time').value=0;$('completed').textContent=r.completed+' / '+r.total;$('ticks').textContent=r.ticks;$('energy').textContent=r.energy_used;$('outcome').textContent=r.status.replaceAll('_',' ');draw();}
function selectScenario(){s=data.scenarios[Number($('scenario').value)];options($('policy'),s.reports.map(x=>x.policy));$('comparison').replaceChildren(...s.reports.map(x=>{const tr=document.createElement('tr');for(const v of [x.policy,x.completed+'/'+x.total,x.ticks,x.energy_used,x.initial_plan_cost??'—',Number.isFinite(x.elapsed_ms)?x.elapsed_ms.toFixed(2):'—',x.status.replaceAll('_',' ')]){const td=document.createElement('td');td.textContent=v;tr.append(td);}return tr;}));selectReport();}
function load(d){data=validate(d);options($('scenario'),data.scenarios.map(a=>a.name));if(Number.isInteger(d.selected_scenario)&&d.selected_scenario>=0&&d.selected_scenario<data.scenarios.length)$('scenario').value=d.selected_scenario;selectScenario();if(d.selected_policy){const i=s.reports.findIndex(x=>x.policy===d.selected_policy);if(i>=0){$('policy').value=i;selectReport();}}$('status').textContent='Loaded '+data.scenarios.length+' scenario(s). Replaying computed experiment data.';}
$('scenario').onchange=selectScenario;$('policy').onchange=selectReport;$('time').oninput=()=>{stop();draw();};
$('play').onclick=()=>{if(!r||!r.ticks)return;if(timer!==null){stop();return;}if(Number($('time').value)>=r.ticks)$('time').value=0;draw();$('play').textContent='Pause';timer=setInterval(()=>{const next=Number($('time').value)+1;if(next>r.ticks){stop();return;}$('time').value=next;draw();if(next===r.ticks)stop();},400);};
$('upload').onchange=async()=>{const id=++loadId,f=$('upload').files[0];if(!f)return;finishWorker();try{if(f.size>5_000_000)throw Error('Maximum file size is 5 MB.');const d=JSON.parse(await f.text());if(id===loadId)load(d);}catch(e){if(id===loadId)$('status').textContent='Import rejected: '+e.message;}};
$('export').onclick=()=>{if(!r)return;const url=URL.createObjectURL(new Blob([JSON.stringify({...data,selected_scenario:Number($('scenario').value),selected_policy:r.policy,scenario:s.name,grid:s.grid,tasks:s.tasks,report:r},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='swarm-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
window.addEventListener('resize',draw);new ResizeObserver(()=>draw()).observe($('map'));fetch('demo.json').then(x=>{if(!x.ok)throw Error('Missing replay');return x.json();}).then(d=>{if(!loadId)load(d);}).catch(e=>{if(!loadId)$('status').textContent=e.message+'; run python experiments.py or import results.';});

$('reset').onclick=()=>{stop();$('time').value=0;draw();};
let worker=null,jobTimer=null;
function finishWorker(){if(worker){worker.terminate();worker=null;}clearTimeout(jobTimer);$('calculate').disabled=false;}
$('calculate').onclick=()=>{
  ++loadId;finishWorker();$('editor-status').textContent='Computing…';
  try{
    const raw={width:Number($('custom-width').value),height:Number($('custom-height').value),walls:JSON.parse($('custom-walls').value),starts:JSON.parse($('custom-starts').value),tasks:JSON.parse($('custom-tasks').value),energy:JSON.parse($('custom-energy').value),fault:$('custom-fault-robot').value===''?null:[Number($('custom-fault-robot').value),Number($('custom-fault-tick').value)]};
    if(JSON.stringify(raw).length>64000)throw Error('Scenario exceeds size limit');
    worker=new Worker('web_worker.mjs',{type:'module'});$('calculate').disabled=true;
    worker.onmessage=e=>{finishWorker();try{if(!e.data.ok)throw Error(e.data.error);load(e.data.data);$('editor-status').textContent='Computed locally: all three policies.';}catch(err){$('editor-status').textContent='Rejected: '+err.message;}};
    worker.onerror=()=>{finishWorker();$('editor-status').textContent='Worker failed; no new results.';};
    jobTimer=setTimeout(()=>{finishWorker();$('editor-status').textContent='Compute deadline exceeded; no new results.';},8000);
    worker.postMessage(raw);
  }catch(err){finishWorker();$('editor-status').textContent='Rejected: '+err.message;}
};
$('edit-current').onclick=()=>{
  if(!s)return;
  $('custom-width').value=s.grid.width;$('custom-height').value=s.grid.height;
  $('custom-walls').value=JSON.stringify(s.grid.walls);$('custom-starts').value=JSON.stringify(s.starts??s.reports[0].trace[0].positions);
  $('custom-tasks').value=JSON.stringify(s.tasks);$('custom-energy').value=JSON.stringify(s.reports[0].trace[0].energy);
  $('custom-fault-robot').value=s.fault?s.fault[0]:'';$('custom-fault-tick').value=s.fault?s.fault[1]:0;
  $('editor-status').textContent='Scenario copied to editor.';
};
