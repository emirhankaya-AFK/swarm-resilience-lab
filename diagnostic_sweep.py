"""Separate instrumented sweep; frozen original result files remain untouched."""
import json
from collections import Counter
from pathlib import Path
from planner import Grid,cbs,prioritized
from simulation import simulate,verify
from audit_v2 import diagnose,path_valid
from scale_v2 import generate,deadline_call,POLICIES,NODE_LIMIT,LIMIT_SECONDS
def run():
    rows=[]
    for mode,policies in POLICIES.items():
        for j,c in enumerate(generate(mode)):
            g=Grid(c["size"],c["size"],frozenset(c["walls"]))
            s,t,h=c["starts"],c["goals"],c["horizon"]
            k=j%len(policies)
            for policy in policies[k:]+policies[:k]:
                notes=[]
                if mode=="mission":
                    fn=lambda:simulate(g,s,t,c["energy"],policy=policy,fault=c["fault"],horizon=h,node_limit=NODE_LIMIT,diagnostic_sink=notes)
                else:
                    notes.append({"stage":"fixed_goal_planning","starts":s,"goals":t,"horizon":h,"node_limit":NODE_LIMIT if policy=="cbs" else None})
                    fn=(lambda:cbs(g,s,t,horizon=h,node_limit=NODE_LIMIT)) if policy=="cbs" else (lambda:prioritized(g,s,t,horizon=h))
                result,ms,timeout=deadline_call(fn,LIMIT_SECONDS)
                if timeout:
                    status="timeout";diagnostic={"category":"wall_deadline","deadline_seconds":LIMIT_SECONDS}
                elif mode=="mission":
                    verify(g,result,t);status=result["status"];diagnostic=diagnose(g,s,t,c["energy"],result,h)
                    assert notes[-1]["status"]==status
                else:
                    status=result.status;diagnostic={"category":status,"expanded":result.expanded}
                    if status=="solved":assert path_valid(g,s,t,result.paths,h)
                assert notes and all(n.get("stage") for n in notes)
                rows.append({"case":c,"policy":policy,"status":status,"stage":notes[-1]["stage"],"diagnostic":diagnostic,"stages":notes,"elapsed_ms":ms})
    assert len(rows)==1080
    failures=[r for r in rows if r["status"] not in ("solved","completed")]
    assert all(r["diagnostic"] and r["stage"] and r["stages"] for r in failures)
    return {"attempts":len(rows),"failures":len(failures),"failure_stages":dict(Counter(r["stage"] for r in failures)),"runs":rows}
if __name__=="__main__":
    r=run();Path("diagnostic-results.json").write_text(json.dumps(r,separators=(",",":"))+"\n");print("DIAGNOSTIC_SWEEP="+json.dumps({k:v for k,v in r.items() if k!="runs"}))
