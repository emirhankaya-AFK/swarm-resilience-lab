"""Reproducible paired-policy experiments and JSON replay generation."""
import argparse,json,time
from pathlib import Path
from planner import Grid
from simulation import simulate,verify

SCENARIOS=[
 ("aisle-crossing",Grid(5,3),[(0,0),(0,2)],[(4,2),(4,0)],[180,180],(0,1)),
 ("warehouse-shelves",Grid(7,5,frozenset({(2,1),(2,2),(4,2),(4,3)})),[(0,0),(0,4),(6,4)],[(6,0),(6,2),(0,2)],[250,250,250],(1,2)),
 ("congested-aisles",Grid(6,4,frozenset({(1,2),(3,1),(4,1),(4,3),(5,3)})),[(1,3),(2,2),(3,2)],[(3,0),(2,0),(2,1)],[200,200,200],(0,1)),
 ("low-energy",Grid(5,3),[(0,0),(0,2)],[(4,2),(4,0)],[65,65],(0,1)),
]
def run():
    out=[]
    for name,g,s,t,e,f in SCENARIOS:
        reports=[]
        for policy in ("cbs","priority","stop"):
            r=simulate(g,s,t,e,policy=policy,fault=f);verify(g,r,t);reports.append(r)
        out.append({"name":name,"grid":{"width":g.width,"height":g.height,"walls":sorted(g.walls)},"starts":s,"tasks":t,"fault":f,"reports":reports})
    return {"schema_version":1,"energy_model":{"move":10,"wait":1,"reserve":10},"scenarios":out}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",default="demo.json");p.add_argument("--print-json",action="store_true");args=p.parse_args()
    start=time.perf_counter();r=run();payload=json.dumps(r,separators=(",",":"));Path(args.output).write_text(payload+"\n")
    for s in r["scenarios"]:
        for q in s["reports"]:print(s["name"],q["policy"],q["status"],f"{q['completed']}/{q['total']}",q["ticks"],q["energy_used"])
    print(f'{sum(len(s["reports"]) for s in r["scenarios"])} verified experiments in {(time.perf_counter()-start)*1000:.1f} ms')
    if args.print_json:print("REPLAY_JSON="+payload)
