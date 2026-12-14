"""Fault-aware fleet execution and independent trace checking."""
from collections import deque
from functools import lru_cache
from planner import Grid,cbs,prioritized,astar,at

MOVE,WAIT,RESERVE=10,1,10  # abstract units; no physical battery claims

def distances(grid,start):
    d={start:0};q=deque([start])
    while q:
        p=q.popleft()
        for x in grid.neighbors(p):
            if x not in d:d[x]=d[p]+1;q.append(x)
    return d

def assign(grid,starts,tasks,energy):
    n=len(starts)
    if not 1<=n==len(tasks)==len(energy)<=8:raise ValueError("Expected 1–8 robots/tasks")
    if len(set(starts))!=n or len(set(tasks))!=n or any(not grid.free(p) for p in (*starts,*tasks)):raise ValueError("Invalid endpoints")
    if any(type(e) is not int or not RESERVE<=e<=1000000 for e in energy):raise ValueError("Invalid energy")
    d=[distances(grid,p) for p in starts]
    @lru_cache(None)
    def solve(i,mask):
        if i==n:return 0,()
        best=None
        for j,q in enumerate(tasks):
            k=d[i].get(q)
            if mask>>j&1 or k is None or MOVE*k+RESERVE>energy[i]:continue
            sub=solve(i+1,mask|1<<j)
            if sub is not None:
                cand=(k+sub[0],(j,)+sub[1])
                if best is None or cand<best:best=cand
        return best
    r=solve(0,0)
    return None if r is None else r[1]

def simulate(grid,starts,tasks,energy,*,policy="cbs",fault=None,horizon=50,node_limit=2000,diagnostic_sink=None):
    if policy not in ("cbs","priority","stop"):raise ValueError("Unknown policy")
    if not 0<=horizon<=500:raise ValueError("Invalid horizon")
    if fault is not None and (len(fault)!=2 or not 0<=fault[0]<len(starts) or not 0<=fault[1]<=horizon):raise ValueError("Invalid fault")
    def note(stage,**details):
        if diagnostic_sink is not None:diagnostic_sink.append({"stage":stage,**details})
    note("assignment",initial_energy=list(energy),starts=list(starts),tasks=list(tasks))
    assigned=assign(grid,starts,tasks,energy)
    pos=list(starts);charge=list(energy);alive=list(range(len(starts)));done=set();trace=[];events=[];expanded=0;failed=None
    def snapshot():trace.append({"positions":list(pos),"energy":list(charge),"failed":failed,"completed":sorted(done)})
    def finish(status):
        if diagnostic_sink is not None:
            note(diagnostic_sink[-1]["stage"],status=status,tick=len(trace)-1,positions=list(pos),energy=list(charge),failed=failed,expanded=expanded)
        return {"policy":policy,"status":status,"assignment":assigned,"completed":len(done),"total":len(tasks),"ticks":len(trace)-1,"energy_used":sum(energy)-sum(charge),"expanded":expanded,"events":events,"trace":trace}
    def mark():
        if assigned is not None:
            for i in alive:
                if pos[i]==tasks[assigned[i]]:done.add(assigned[i])
    def step(next_pos):
        costs=[(MOVE if next_pos[i]!=pos[i] else WAIT) if i in alive else 0 for i in range(len(pos))]
        if any(charge[i]-costs[i]<RESERVE for i in alive):
            if diagnostic_sink is not None:note(diagnostic_sink[-1]['stage'],required_costs=costs,reserve=RESERVE,available=list(charge))
            return False
        for i in range(len(pos)):charge[i]-=costs[i]
        pos[:]=next_pos;mark();snapshot();return True
    def plan(g,ids):
        nonlocal expanded
        args=(g,[pos[i] for i in ids],[tasks[assigned[i]] for i in ids])
        p=prioritized(*args,horizon=horizon) if policy=="priority" else cbs(*args,horizon=horizon,node_limit=node_limit)
        expanded+=p.expanded;return p
    mark();snapshot()
    if assigned is None:return finish("assignment_infeasible")
    note('initial_planning',assignment=assigned,horizon=horizon,node_limit=node_limit)
    initial=plan(grid,alive)
    if initial.status!="solved":return finish(initial.status)
    note('initial_execution',planned_ticks=initial.makespan,expanded=initial.expanded)
    for t in range(initial.makespan+1):
        if t and not step([at(p,t) for p in initial.paths]):return finish("energy_reserve_stop")
        if fault is not None and t==fault[1]:
            failed=fault[0];alive.remove(failed);events.append({"tick":t,"type":"robot_stop","robot":failed});trace[-1]["failed"]=failed;break
    if failed is None:return finish("completed")
    note("fault_response",failed=failed,tick=len(trace)-1,stopped_cell=pos[failed])
    if policy=="stop":return finish("fault_stop")
    if not alive:return finish("no_survivors")
    blocked=pos[failed];recovery_grid=Grid(grid.width,grid.height,grid.walls|{blocked})
    if any(tasks[assigned[i]]==blocked for i in alive):return finish("blocked_goal")
    note('recovery_planning',survivors=list(alive),blocked=blocked,horizon=horizon,node_limit=node_limit)
    recovery=plan(recovery_grid,alive)
    if recovery.status!="solved":return finish(recovery.status)
    events.append({"tick":len(trace)-1,"type":"replanned","robot":failed})
    note('recovery_execution',planned_ticks=recovery.makespan,expanded=recovery.expanded)
    for t in range(1,recovery.makespan+1):
        nxt=list(pos)
        for j,i in enumerate(alive):nxt[i]=at(recovery.paths[j],t)
        if not step(nxt):return finish("energy_reserve_stop")
    lost=assigned[failed]
    if lost in done:return finish("completed")
    target=tasks[lost];choices=[]
    note('transfer_planning',lost_task=lost,target=target,survivors=list(alive),horizon=horizon)
    for i in alive:
        obstacles=grid.walls|set(pos[j] for j in range(len(pos)) if j!=i)
        g=Grid(grid.width,grid.height,frozenset(obstacles))
        if not g.free(target):continue
        p=astar(g,pos[i],target,i,horizon=horizon)
        if p is None:continue
        steps=len(p)-1
        if charge[i]-MOVE*steps<RESERVE or any(charge[j]-WAIT*steps<RESERVE for j in alive if j!=i):continue
        choices.append((steps,i,p))
    if not choices:return finish("task_reassignment_infeasible")
    _,i,p=min(choices);events.append({"tick":len(trace)-1,"type":"task_reassigned","robot":i,"task":lost})
    note('transfer_execution',robot=i,steps=len(p)-1)
    for q in p[1:]:
        nxt=list(pos);nxt[i]=q
        if not step(nxt):return finish("energy_reserve_stop")
    done.add(lost);trace[-1]["completed"]=sorted(done)
    return finish("completed")

def verify(grid,report,tasks=None):
    """Independent occupancy, transition, energy and completion invariants."""
    trace=report["trace"]
    assert len(trace)==report["ticks"]+1
    for t,f in enumerate(trace):
        assert len(set(f["positions"]))==len(f["positions"])
        assert all(grid.free(p) for p in f["positions"])
        assert all(e>=RESERVE for e in f["energy"])
        assert len(set(f["completed"]))==len(f["completed"])
        if not t:continue
        prev=trace[t-1];a,b=prev["positions"],f["positions"]
        assert all(not(a[i]==b[j] and a[j]==b[i]) for i in range(len(a)) for j in range(i+1,len(a)))
        assert set(prev["completed"])<=set(f["completed"])
        for i,(p,q) in enumerate(zip(a,b)):
            assert abs(p[0]-q[0])+abs(p[1]-q[1])<=1
            expected=0 if prev["failed"]==i else (MOVE if p!=q else WAIT)
            assert prev["energy"][i]-f["energy"][i]==expected
            if prev["failed"]==i:assert p==q and f["failed"]==i
        if tasks is not None:
            for j in set(f["completed"])-set(prev["completed"]):
                assert tasks[j] in b
    assert report["completed"]==len(trace[-1]["completed"])
    assert report["energy_used"]==sum(trace[0]["energy"])-sum(trace[-1]["energy"])
    if report["status"]=="completed":assert report["completed"]==report["total"]
    return True
