// Bounded browser implementation of the verified discrete Python mission model.
const MOVE=10,WAIT=1,RESERVE=10,H=50,NODE_LIMIT=300;
class Heap{
  constructor(cmp){this.a=[];this.cmp=cmp;}
  push(x){const a=this.a;a.push(x);let i=a.length-1;while(i){const p=(i-1)>>1;if(this.cmp(a[p],x)<=0)break;a[i]=a[p];i=p;}a[i]=x;}
  pop(){const a=this.a,r=a[0],x=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&this.cmp(a[j+1],a[j])<0)j++;if(this.cmp(a[j],x)>=0)break;a[i]=a[j];i=j;}a[i]=x;}return r;}
  get length(){return this.a.length;}
}
const lex=(a,b)=>{for(let i=0;i<Math.min(a.length,b.length);i++)if(a[i]!==b[i])return a[i]-b[i];return a.length-b.length;};
const at=(p,t)=>p[Math.min(t,p.length-1)];
const cost=ps=>ps.reduce((n,p)=>n+p.length-1,0);
const makespan=ps=>Math.max(0,...ps.map(p=>p.length-1));
function integer(v,lo,hi){if(!Number.isInteger(v)||v<lo||v>hi)throw Error('Integer outside permitted range');return v;}
export function parseScenario(raw){
  if(!raw||typeof raw!=='object')throw Error('Invalid scenario');
  const w=integer(raw.width,2,16),h=integer(raw.height,2,16),size=w*h;
  const enc=p=>{if(!Array.isArray(p)||p.length!==2)throw Error('Invalid cell');return integer(p[0],0,w-1)*h+integer(p[1],0,h-1);};
  const cells=(a,max)=>{if(!Array.isArray(a)||a.length>max)throw Error('Invalid cell list');const p=a.map(enc);if(new Set(p).size!==p.length)throw Error('Duplicate cell');return p;};
  const walls=cells(raw.walls??[],size),starts=cells(raw.starts,6),tasks=cells(raw.tasks,6);
  if(!starts.length||starts.length!==tasks.length||[...starts,...tasks].some(p=>walls.includes(p)))throw Error('Invalid robot starts or tasks');
  if(!Array.isArray(raw.energy)||raw.energy.length!==starts.length)throw Error('Energy list must match robot count');
  const energy=raw.energy.map(e=>integer(e,10,1000000));
  let fault=null;if(raw.fault!==null&&raw.fault!==undefined){if(!Array.isArray(raw.fault)||raw.fault.length!==2)throw Error('Invalid fault');fault=[integer(raw.fault[0],0,starts.length-1),integer(raw.fault[1],0,H)];}
  return {w,h,size,walls,starts,tasks,energy,fault,decode:p=>[Math.floor(p/h),p%h]};
}
function engine(s){
  let budget=500000;
  const tick=()=>{if(--budget<0)throw Error('Compute budget exhausted; reduce map or robot count.');};
  const neighbors=(p,blocked)=>{const x=Math.floor(p/s.h),y=p%s.h;return [[x,y],[x+1,y],[x-1,y],[x,y+1],[x,y-1]].filter(([a,b])=>a>=0&&a<s.w&&b>=0&&b<s.h&&!blocked.has(a*s.h+b)).map(([a,b])=>a*s.h+b);};
  const man=(a,b)=>Math.abs(Math.floor(a/s.h)-Math.floor(b/s.h))+Math.abs(a%s.h-b%s.h);
  const walls=new Set(s.walls);
  function astar(start,goal,cs,blocked){
    if(blocked.has(start)||blocked.has(goal))return null;
    const v=new Set(),e=new Set();let last=-1;
    for(const [t,d,o] of cs){if(o===-1){v.add(t+','+d);if(d===goal)last=Math.max(last,t);}else{e.add(t+','+o+','+d);if(o===goal&&d===goal)last=Math.max(last,t);}}
    if(v.has('0,'+start))return null;
    const q=new Heap(lex),parent=new Map([[start,-1]]);q.push([man(start,goal),0,start]);
    while(q.length){tick();const [,t,p]=q.pop(),id=t*s.size+p;
      if(p===goal&&t>=last){const path=[];let x=id;while(x!==-1){path.push(x%s.size);x=parent.get(x);}return path.reverse();}
      if(t>=H)continue;
      for(const n of neighbors(p,blocked)){const ni=(t+1)*s.size+n;if(parent.has(ni)||v.has((t+1)+','+n)||e.has((t+1)+','+p+','+n))continue;parent.set(ni,id);q.push([t+1+man(n,goal),t+1,n]);}
    }return null;
  }
  function conflict(ps){
    for(let t=0;t<=makespan(ps);t++)for(let a=0;a<ps.length;a++)for(let b=a+1;b<ps.length;b++){
      const pa=at(ps[a],t),pb=at(ps[b],t);
      if(pa===pb)return [[a,t,pa,-1],[b,t,pb,-1]];
      if(t&&at(ps[a],t-1)===pb&&at(ps[b],t-1)===pa)return [[a,t,pa,pb],[b,t,pb,pa]];
    }return null;
  }
  function plan(starts,goals,policy,blocked){
    if(policy==='priority'){
      const ps=[];
      for(let i=0;i<starts.length;i++){const cs=[];for(const p of ps)for(let t=0;t<=H;t++){cs.push([t,at(p,t),-1]);if(t)cs.push([t,at(p,t-1),at(p,t)]);}
        const q=astar(starts[i],goals[i],cs,blocked);if(!q)return {status:'priority_failure',expanded:i+1};ps.push(q);}
      return {status:'solved',paths:ps,expanded:ps.length};
    }
    const ps=starts.map((p,i)=>astar(p,goals[i],[],blocked));
    if(ps.some(p=>!p))return {status:'infeasible_within_horizon',expanded:0};
    let serial=0,expanded=0;const heap=new Heap((a,b)=>a.cost-b.cost||a.serial-b.serial),seen=new Set(['']);
    const push=(cs,paths)=>heap.push({cs,paths,cost:cost(paths),serial:serial++});
    push([],ps);
    while(heap.length&&expanded<NODE_LIMIT){tick();const n=heap.pop();expanded++;const f=conflict(n.paths);
      if(!f)return {status:'solved',paths:n.paths,expanded};
      for(const c of f){const [i]=c,cs=[...n.cs,c],key=cs.map(String).sort().join(';');if(seen.has(key))continue;seen.add(key);
        const p=astar(starts[i],goals[i],cs.filter(x=>x[0]===i).map(x=>x.slice(1)),blocked);
        if(p){const paths=n.paths.slice();paths[i]=p;push(cs,paths);}}
    }return {status:heap.length?'search_limit':'infeasible_within_horizon',expanded};
  }
  function assign(){
    const ds=s.starts.map(p=>{const d=new Map([[p,0]]),q=[p];for(let k=0;k<q.length;k++)for(const n of neighbors(q[k],walls))if(!d.has(n)){d.set(n,d.get(q[k])+1);q.push(n);}return d;});
    let best=null;
    function rec(i,used,score,seq){if(i===s.starts.length){const a=[score,...seq];if(!best||lex(a,best)<0)best=a;return;}
      for(let j=0;j<s.tasks.length;j++){const d=ds[i].get(s.tasks[j]);if(!used.has(j)&&d!==undefined&&MOVE*d+RESERVE<=s.energy[i]){used.add(j);rec(i+1,used,score+d,[...seq,j]);used.delete(j);}}}
    rec(0,new Set(),0,[]);return best?best.slice(1):null;
  }
  function mission(policy){
    const assignment=assign(),pos=s.starts.slice(),energy=s.energy.slice(),alive=s.starts.map((_,i)=>i),done=new Set(),trace=[],events=[];
    let failed=null,expanded=0,initialCost=null;
    function mark(){if(assignment)for(const i of alive)if(pos[i]===s.tasks[assignment[i]])done.add(assignment[i]);}
    function snapshot(){trace.push({positions:pos.map(s.decode),energy:energy.slice(),failed,completed:[...done].sort((a,b)=>a-b)});}
    function finish(status){return {policy,status,assignment,completed:done.size,total:s.tasks.length,ticks:trace.length-1,energy_used:s.energy.reduce((n,e,i)=>n+e-energy[i],0),expanded,initial_plan_cost:initialCost,events,trace};}
    function step(next){const costs=pos.map((p,i)=>alive.includes(i)?p===next[i]?WAIT:MOVE:0);if(energy.some((e,i)=>e-costs[i]<RESERVE))return false;
      for(let i=0;i<pos.length;i++){energy[i]-=costs[i];pos[i]=next[i];}mark();snapshot();return true;}
    function runPlan(blocked){const p=plan(alive.map(i=>pos[i]),alive.map(i=>s.tasks[assignment[i]]),policy,blocked);expanded+=p.expanded;return p;}
    mark();snapshot();if(!assignment)return finish('assignment_infeasible');
    const initial=runPlan(walls);if(initial.status!=='solved')return finish(initial.status);initialCost=cost(initial.paths);
    for(let t=0;t<=makespan(initial.paths);t++){if(t&&!step(initial.paths.map(p=>at(p,t))))return finish('energy_reserve_stop');
      if(s.fault&&t===s.fault[1]){failed=s.fault[0];alive.splice(alive.indexOf(failed),1);events.push({tick:t,type:'robot_stop',robot:failed});trace.at(-1).failed=failed;break;}}
    if(failed===null)return finish('completed');if(policy==='stop')return finish('fault_stop');if(!alive.length)return finish('no_survivors');
    const blocked=new Set([...walls,pos[failed]]);if(alive.some(i=>s.tasks[assignment[i]]===pos[failed]))return finish('blocked_goal');
    const recovery=runPlan(blocked);if(recovery.status!=='solved')return finish(recovery.status);
    events.push({tick:trace.length-1,type:'replanned',robot:failed});
    for(let t=1;t<=makespan(recovery.paths);t++){const next=pos.slice();alive.forEach((i,j)=>next[i]=at(recovery.paths[j],t));if(!step(next))return finish('energy_reserve_stop');}
    const lost=assignment[failed];if(done.has(lost))return finish('completed');
    let best=null;for(const i of alive){const b=new Set([...walls,...pos.filter((_,j)=>j!==i)]),p=astar(pos[i],s.tasks[lost],[],b);
      if(!p)continue;const steps=p.length-1;if(energy[i]-MOVE*steps<RESERVE||alive.some(j=>j!==i&&energy[j]-WAIT*steps<RESERVE))continue;
      if(!best||steps<best.steps||steps===best.steps&&i<best.i)best={steps,i,p};}
    if(!best)return finish('task_reassignment_infeasible');
    events.push({tick:trace.length-1,type:'task_reassigned',robot:best.i,task:lost});
    for(const q of best.p.slice(1)){const next=pos.slice();next[best.i]=q;if(!step(next))return finish('energy_reserve_stop');}
    done.add(lost);trace.at(-1).completed=[...done].sort((a,b)=>a-b);return finish('completed');
  }
  return mission;
}
export function calculate(raw){
  const s=parseScenario(raw);
  const reports=['cbs','priority','stop'].map(p=>{const t=performance.now(),r=engine(s)(p);r.elapsed_ms=performance.now()-t;return r;});
  return {schema_version:1,scenarios:[{name:'Custom mission',grid:{width:s.w,height:s.h,walls:s.walls.map(s.decode)},starts:s.starts.map(s.decode),tasks:s.tasks.map(s.decode),fault:s.fault,reports}]};
}
