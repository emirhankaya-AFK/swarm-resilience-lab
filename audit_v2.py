"""Independent checks for the frozen V1 policy results."""
import json
from collections import Counter, deque
from itertools import permutations, product
from pathlib import Path
from planner import Grid, cbs, prioritized
from simulation import simulate, MOVE, WAIT, RESERVE
from benchmark import generate

def neighbors(g,p,wait=False):
    x,y=p
    candidates=[(x+1,y),(x-1,y),(x,y+1),(x,y-1)]
    if wait:candidates.append(p)
    return [q for q in candidates if 0<=q[0]<g.width and 0<=q[1]<g.height and q not in g.walls]

def distances(g,start,blocked=()):
    blocked=set(blocked)
    if start in blocked:return {}
    d={start:0};queue=deque([start])
    while queue:
        p=queue.popleft()
        for q in neighbors(g,p):
            if q not in blocked and q not in d:d[q]=d[p]+1;queue.append(q)
    return d

def path_valid(g,starts,goals,paths,horizon):
    if len(paths)!=len(starts):return False
    for s,t,p in zip(starts,goals,paths):
        if not p or p[0]!=s or p[-1]!=t or len(p)-1>horizon:return False
        if any(q not in neighbors(g,p[i],True) for i,q in enumerate(p[1:])):return False
        if any(q in g.walls or not (0<=q[0]<g.width and 0<=q[1]<g.height) for q in p):return False
    prev=None
    for tick in range(horizon+1):
        now=[p[min(tick,len(p)-1)] for p in paths]
        if len(set(now))!=len(now):return False
        if prev and any(prev[i]==now[j] and prev[j]==now[i] for i in range(len(now)) for j in range(i+1,len(now))):return False
        prev=now
    return True

def oracle(g,starts,goals,horizon):
    def enumerate_paths(start,goal):
        out=[]
        def visit(p):
            if p[-1]==goal:out.append(p)
            if len(p)-1<horizon:
                for q in neighbors(g,p[-1],True):visit(p+(q,))
        visit((start,))
        return out
    best=None
    for ps in product(*(enumerate_paths(s,t) for s,t in zip(starts,goals))):
        cost=sum(len(p)-1 for p in ps)
        if (best is None or cost<best) and path_valid(g,starts,goals,ps,horizon):best=cost
    return best

def allocation_reference(g,starts,tasks,energy):
    d=[distances(g,s) for s in starts]
    reachable=[]; feasible=[]
    for p in permutations(range(len(starts))):
        if all(tasks[j] in d[i] for i,j in enumerate(p)):
            candidate=(sum(d[i][tasks[j]] for i,j in enumerate(p)),p)
            reachable.append(candidate)
            if all(MOVE*d[i][tasks[j]]+RESERVE<=energy[i] for i,j in enumerate(p)):feasible.append(candidate)
    return (min(feasible)[1] if feasible else None, len(reachable), len(feasible))

def diagnose(g,starts,tasks,energy,report,horizon):
    status=report["status"]
    if status=="assignment_infeasible":
        assignment,reachable,feasible=allocation_reference(g,starts,tasks,energy)
        assert assignment is None
        return {"category":"unreachable_matching" if not reachable else "energy_filtered_matching","reachable_matchings":reachable,"energy_feasible_matchings":feasible}
    if status=="task_reassignment_infeasible":
        frame=report["trace"][-1];positions=frame["positions"];charge=frame["energy"];failed=frame["failed"]
        target=tasks[report["assignment"][failed]];candidates=[]
        for i,p in enumerate(positions):
            if i==failed:continue
            blocked=[q for j,q in enumerate(positions) if i!=j]
            length=distances(g,p,blocked).get(target)
            enough=length is not None and charge[i]-MOVE*length>=RESERVE and all(charge[j]-WAIT*length>=RESERVE for j in range(len(positions)) if j not in (i,failed))
            candidates.append({"robot":i,"distance":length,"energy_feasible":enough,"within_horizon":length is not None and length<=horizon})
        assert not any(c["energy_feasible"] and c["within_horizon"] for c in candidates)
        reachable=[c for c in candidates if c["distance"] is not None]
        category="transfer_blocked" if not reachable else "transfer_horizon" if any(c["energy_feasible"] for c in reachable) else "transfer_energy"
        return {"category":category,"candidates":candidates}
    return {"category":status}

def audit():
    g=Grid(2,2);cells=[(x,y) for x in range(2) for y in range(2)]
    counts=Counter()
    for starts in permutations(cells,2):
        for goals in permutations(cells,2):
            ref=oracle(g,starts,goals,4)
            c=cbs(g,starts,goals,horizon=4,node_limit=10000)
            p=prioritized(g,starts,goals,horizon=4)
            assert (c.status=="solved")== (ref is not None)
            if ref is not None:
                assert path_valid(g,starts,goals,c.paths,4) and c.cost==ref
                counts["cbs_optimum"]+=1
            if p.status=="solved":
                assert path_valid(g,starts,goals,p.paths,4) and ref is not None and p.cost>=ref
                counts["priority_valid"]+=1
                if p.cost>ref:counts["priority_suboptimal"]+=1
            elif ref is not None:counts["priority_failed_feasible"]+=1
            counts["oracle_cases"]+=1
    failures=[];outcomes={}
    for i,g,s,t,e,f,_ in generate(2026,24):
        ref,_,_=allocation_reference(g,s,t,e)
        for policy in ("cbs","priority"):
            r=simulate(g,s,t,e,policy=policy,fault=f,horizon=32,node_limit=300)
            assert r["assignment"]==ref
            outcomes.setdefault(policy,Counter())[r["status"]]+=1
            if r["status"]!="completed":
                failures.append({"case":i+1,"policy":policy,"status":r["status"],**diagnose(g,s,t,e,r,32)})
    return {"oracle":dict(counts),"assignment_cases":24,"outcomes":outcomes,"failures":failures}

if __name__=="__main__":
    result=audit()
    Path("audit-results.json").write_text(json.dumps(result,indent=2)+"\n")
    print("AUDIT_V2="+json.dumps(result,separators=(",",":")))
