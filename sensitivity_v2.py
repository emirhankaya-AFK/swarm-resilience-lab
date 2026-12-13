"""Supplementary fixed-goal resource sensitivity; does not change the frozen study."""
import json
import platform
import statistics
from collections import Counter
from pathlib import Path
from planner import Grid,cbs,prioritized
from audit_v2 import path_valid
from scale_v2 import generate,deadline_call,percentile

CONFIGS=[("CBS-350-150","cbs",.35,150),("CBS-350-600","cbs",.35,600),
         ("CBS-1000-150","cbs",1.,150),("CBS-1000-600","cbs",1.,600),
         ("Priority-350","priority",.35,None),("Priority-1000","priority",1.,None)]
def run():
    cases=[]
    for i,case in enumerate(generate("planner")):
        g=Grid(case["size"],case["size"],frozenset(case["walls"]))
        s,t,h=case["starts"],case["goals"],case["horizon"]
        rows={}
        for name,policy,seconds,limit in CONFIGS[i%6:]+CONFIGS[:i%6]:
            fn=(lambda:cbs(g,s,t,horizon=h,node_limit=limit)) if policy=="cbs" else (lambda:prioritized(g,s,t,horizon=h))
            r,ms,timeout=deadline_call(fn,seconds)
            solved=not timeout and r.status=="solved"
            if solved:assert path_valid(g,s,t,r.paths,h)
            rows[name]={"status":"timeout" if timeout else r.status,"elapsed_ms":ms,
                        "cost":r.cost if solved else None,"makespan":r.makespan if solved else None,
                        "expanded":None if timeout else r.expanded}
        cases.append({"case":case,"runs":rows})
    summary={}
    for name,*_ in CONFIGS:
        rs=[c["runs"][name] for c in cases]
        summary[name]={"attempts":len(rs),"outcomes":dict(Counter(r["status"] for r in rs)),
                       "solved":sum(r["status"]=="solved" for r in rs),
                       "p50_ms":percentile([r["elapsed_ms"] for r in rs],.5),
                       "p95_ms":percentile([r["elapsed_ms"] for r in rs],.95)}
    base="CBS-350-150"
    effects={}
    for target in ("CBS-350-600","CBS-1000-150","CBS-1000-600"):
        pairs=[(c["runs"][base],c["runs"][target]) for c in cases]
        effects[target]={"newly_solved":sum(a["status"]!="solved" and b["status"]=="solved" for a,b in pairs),
                         "lost_solved":sum(a["status"]=="solved" and b["status"]!="solved" for a,b in pairs),
                         "transitions":dict(Counter(a["status"]+" -> "+b["status"] for a,b in pairs))}
    contradictions=[]
    for c in cases:
        for a,b in (("CBS-350-150","Priority-350"),("CBS-1000-600","Priority-1000")):
            if c["runs"][a]["status"]=="infeasible_within_horizon" and c["runs"][b]["status"]=="solved":
                contradictions.append({"case":c["case"]["id"],"cbs":a,"priority":b})
    return {"baseline_commit":"d2b4703a67b572dc7f1293fda49649efec786445","platform":platform.platform(),
            "configs":CONFIGS,"cases":cases,"summary":summary,"effects":effects,"infeasibility_contradictions":contradictions}
if __name__=="__main__":
    result=run()
    assert len(result["cases"])==180 and sum(len(c["runs"]) for c in result["cases"])==1080
    Path("sensitivity-v2-results.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
    print("SENSITIVITY_V2="+json.dumps({k:result[k] for k in ("summary","effects","infeasibility_contradictions")},separators=(",",":")),flush=True)
