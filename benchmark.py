"""Paired, seeded grid experiments. Descriptive results, not a field trial."""
import argparse,json,random
from pathlib import Path
from collections import Counter
from statistics import mean
from planner import Grid
from simulation import simulate,verify

POLICIES=("cbs","priority","stop")

def generate(seed=2026,cases=24):
    if not 1<=cases<=60:raise ValueError("Cases must be 1–60")
    rng=random.Random(seed)
    for i in range(cases):
        n=2+i%4
        density=(0.10,0.22,0.30)[(i//4)%3]
        cells=[(x,y) for y in range(7) for x in range(7)]
        walls=frozenset(rng.sample(cells,round(len(cells)*density)))
        free=[p for p in cells if p not in walls]
        endpoints=rng.sample(free,2*n)
        starts,tasks=endpoints[:n],endpoints[n:]
        energy=[rng.choice((120,180,240)) for _ in starts]
        fault=(rng.randrange(n),rng.choice((1,2,3)))
        yield i,Grid(7,7,walls),starts,tasks,energy,fault,density

def run(seed=2026,cases=24):
    scenarios=[]
    for i,g,s,t,e,f,d in generate(seed,cases):
        reports=[]
        for policy in POLICIES:
            r=simulate(g,s,t,e,policy=policy,fault=f,horizon=32,node_limit=300)
            verify(g,r,t)
            reports.append(r)
        scenarios.append({"name":f"seed-{seed}-case-{i+1:02d}","grid":{"width":g.width,"height":g.height,"walls":sorted(g.walls)},"starts":s,"tasks":t,"fault":f,"initial_energy":e,"wall_fraction":len(g.walls)/49,"reports":reports})
    summary={}
    for policy in POLICIES:
        rs=[next(r for r in s["reports"] if r["policy"]==policy) for s in scenarios]
        faulted=[r for r in rs if any(ev["type"]=="robot_stop" for ev in r["events"])]
        full=lambda r:r["completed"]==r["total"]
        summary[policy]={"trials":len(rs),"full_missions":sum(map(full,rs)),"tasks_completed":sum(r["completed"] for r in rs),"tasks_total":sum(r["total"] for r in rs),"fault_injected":len(faulted),"full_after_fault":sum(map(full,faulted)),"mean_ticks":mean(r["ticks"] for r in rs),"mean_energy_used":mean(r["energy_used"] for r in rs),"outcomes":dict(sorted(Counter(r["status"] for r in rs).items()))}
    return {"schema_version":1,"seed":seed,"cases":cases,"energy_model":{"move":10,"wait":1,"reserve":10},"summary":summary,"scenarios":scenarios}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=2026)
    p.add_argument("--cases",type=int,default=24)
    p.add_argument("--output",default="benchmark-results.json")
    a=p.parse_args();r=run(a.seed,a.cases)
    Path(a.output).write_text(json.dumps(r,separators=(",",":"))+"\n")
    print("BENCHMARK_SUMMARY="+json.dumps(r["summary"],sort_keys=True))
    print(f'{a.cases*len(POLICIES)} independently checked paired-policy runs')
if __name__=="__main__":main()
