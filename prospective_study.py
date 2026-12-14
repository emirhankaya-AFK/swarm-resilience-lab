"""Execute the already committed prospective study; no outcome-dependent selection."""
import json,random,statistics
from pathlib import Path
from collections import Counter
from planner import Grid
from scale_v2 import attempt,percentile
PROTOCOL=Path("docs/preregistered-energy-hypothesis.json")
def run():
    p=json.loads(PROTOCOL.read_text());pairs=[]
    for seed in p["seeds"]:
        rng=random.Random(seed)
        for j in range(p["cases_per_seed"]):
            cells=[(x,y) for y in range(8) for x in range(8)]
            walls=frozenset(rng.sample(cells,p["walls"]))
            endpoints=rng.sample([c for c in cells if c not in walls],6)
            fault=(rng.randrange(3),p["fault_ticks"][j%3])
            arms={}
            for arm in (("low","high") if len(pairs)%2==0 else ("high","low")):
                case={"mode":"mission","size":8,"robots":3,"walls":sorted(walls),"starts":endpoints[:3],"goals":endpoints[3:],"energy":[p["energy_"+arm]]*3,"fault":fault,"horizon":p["horizon"]}
                # The preregistered CBS cap differs from the frozen scale study.
                from simulation import simulate,verify
                from scale_v2 import deadline_call
                from audit_v2 import diagnose
                grid=Grid(8,8,walls)
                result,ms,timeout=deadline_call(lambda:simulate(grid,case["starts"],case["goals"],case["energy"],policy="cbs",fault=fault,horizon=p["horizon"],node_limit=p["node_limit"]),p["deadline_seconds"])
                if timeout:row={"status":"timeout","success":False,"credited_completed":0,"diagnostic":{"category":"wall_deadline"},"elapsed_ms":ms,"report":None}
                else:
                    verify(grid,result,case["goals"])
                    row={"status":result["status"],"success":result["completed"]==3,"credited_completed":result["completed"],"diagnostic":diagnose(grid,case["starts"],case["goals"],case["energy"],result,p["horizon"]),"elapsed_ms":ms,"report":result}
                arms[arm]=row
            pairs.append({"seed":seed,"index":j,"walls":sorted(walls),"starts":endpoints[:3],"goals":endpoints[3:],"fault":fault,"arms":arms})
    assert len(pairs)==120
    delta=[int(r["arms"]["high"]["success"])-int(r["arms"]["low"]["success"]) for r in pairs]
    rng=random.Random(73191);boot=[statistics.mean(rng.choices(delta,k=len(delta))) for _ in range(1000)]
    effect=statistics.mean(delta);ci=[percentile(boot,.025),percentile(boot,.975)]
    summary={"pairs":len(pairs),"difference":effect,"ci95":ci,"supported":effect>=p["threshold"] and ci[0]>0,"arms":{}}
    for a in ("low","high"):
        rows=[r["arms"][a] for r in pairs]
        summary["arms"][a]={"successes":sum(r["success"] for r in rows),"timeouts":sum(r["status"]=="timeout" for r in rows),"credited_tasks":sum(r["credited_completed"] for r in rows),"categories":dict(Counter(r["diagnostic"]["category"] for r in rows))}
    return {"protocol":p,"preregistered_commit":"ee9f733e815c3be0f249af3f891f0955f14aa608","summary":summary,"pairs":pairs}
if __name__=="__main__":
    r=run();Path("prospective-results.json").write_text(json.dumps(r,separators=(",",":"))+"\n")
    print("PROSPECTIVE_STUDY="+json.dumps(r["summary"],separators=(",",":")))
