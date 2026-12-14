"""Frozen-protocol paired study. Run on Linux (POSIX per-attempt wall deadlines)."""
import argparse
import itertools
import json
import math
import platform
import random
import signal
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from planner import Grid, cbs, prioritized
from simulation import simulate, verify
from audit_v2 import path_valid, diagnose

SEEDS = (2026, 2027, 2028)
SIZES = (12, 20, 32)
DENSITIES = (0.10, 0.22, 0.30)
LIMIT_SECONDS = 0.35
NODE_LIMIT = 150
POLICIES = {"planner": ("cbs", "priority"), "mission": ("cbs", "priority", "stop")}

def generate(mode):
    if mode not in POLICIES:
        raise ValueError("Unknown study stratum")
    robots = (4, 8, 12, 16) if mode == "planner" else (4, 6, 8)
    cellspecs = list(itertools.product(SIZES, robots, DENSITIES))
    total = 180 if mode == "planner" else 240
    for i in range(total):
        size, n, density = cellspecs[i % len(cellspecs)]
        repeat = i // len(cellspecs)
        seed = SEEDS[repeat % len(SEEDS)]
        rng = random.Random(seed * 100000 + i)
        cells = [(x, y) for y in range(size) for x in range(size)]
        walls = frozenset(rng.sample(cells, round(size * size * density)))
        free = [p for p in cells if p not in walls]
        crossing = mode == "planner" and repeat % 2 == 0
        if crossing:
            left = [p for p in free if p[0] < size // 2]
            right = [p for p in free if p[0] >= size // 2]
            if min(len(left), len(right)) >= n:
                l, r = rng.sample(left, n), rng.sample(right, n)
                starts = [l[j] if j % 2 == 0 else r[j] for j in range(n)]
                goals = [r[j] if j % 2 == 0 else l[j] for j in range(n)]
                # Each side uses disjoint indices for starts and goals, but paired swaps are allowed.
            else:
                ep = rng.sample(free, 2 * n)
                starts, goals = ep[:n], ep[n:]
                crossing = False
        else:
            ep = rng.sample(free, 2 * n)
            starts, goals = ep[:n], ep[n:]
        energy_profile = ("low", "medium", "high")[(repeat + i % 3) % 3] if mode == "mission" else None
        unit = {"low": 6, "medium": 12, "high": 25}.get(energy_profile, 0)
        energy = [10 + size * unit + rng.randrange(0, 31) for _ in starts] if mode == "mission" else None
        fault = (rng.randrange(n), (1, 3, 5)[(repeat + i // 3) % 3]) if mode == "mission" else None
        yield {
            "id": f"{mode}-{i+1:03d}", "mode": mode, "seed": seed,
            "held_out": seed == 2028, "size": size, "robots": n, "density": density,
            "actual_density": len(walls)/(size*size), "crossing": crossing,
            "energy_profile": energy_profile, "walls": sorted(walls),
            "starts": starts, "goals": goals, "energy": energy, "fault": fault,
            "horizon": min(128, 3*size+12),
        }

class DeadlineExceeded(Exception):
    pass

def deadline_call(fn, seconds=LIMIT_SECONDS):
    """POSIX main-thread deadline, excluding subsequent independent verification."""
    if not hasattr(signal, "setitimer"):
        raise RuntimeError("Run this benchmark on Linux/WSL; POSIX deadlines are required")
    def alarm(signum, frame):
        raise DeadlineExceeded()
    previous = signal.signal(signal.SIGALRM, alarm)
    start = time.perf_counter_ns()
    try:
        # Include arming and disarming inside the exception boundary. A one-shot
        # alarm delivered while disarming is a timeout, never an aborted sweep.
        try:
            signal.setitimer(signal.ITIMER_REAL, seconds)
            result = fn()
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        timed_out = False
    except DeadlineExceeded:
        result, timed_out = None, True
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    elapsed_ms = (time.perf_counter_ns()-start)/1e6
    if elapsed_ms >= seconds*1000:
        result, timed_out = None, True
    return result, elapsed_ms, timed_out

def attempt(case, policy, seconds=LIMIT_SECONDS):
    grid = Grid(case["size"], case["size"], frozenset(case["walls"]))
    s,t,h = case["starts"], case["goals"], case["horizon"]
    if case["mode"] == "planner":
        fn = (lambda: cbs(grid,s,t,horizon=h,node_limit=NODE_LIMIT)) if policy == "cbs" else (lambda: prioritized(grid,s,t,horizon=h))
    else:
        fn = lambda: simulate(grid,s,t,case["energy"],policy=policy,fault=case["fault"],horizon=h,node_limit=NODE_LIMIT)
    r, ms, timeout = deadline_call(fn,seconds)
    row = {"policy":policy,"elapsed_ms":ms,"timeout":timeout,"verified_trace":False}
    if timeout:
        return {**row,"status":"timeout","success":False,"cost":None,"makespan":None,
                "completed":None,"credited_completed":0,"total":case["robots"],
                "energy_used":None,"ticks":None,"diagnostic":{"category":"wall_deadline","stage":case["mode"]}}
    if case["mode"] == "planner":
        solved = r.status == "solved"
        if solved:
            assert path_valid(grid,s,t,r.paths,h)
        return {**row,"status":r.status,"success":solved,"cost":r.cost if solved else None,
                "makespan":r.makespan if solved else None,"completed":None,
                "credited_completed":0,"total":case["robots"],"energy_used":None,"ticks":None,
                "verified_trace":solved,"paths":r.paths if solved else None,
                "diagnostic":{"category":r.status,"stage":"fixed_goal_planning"}}
    verify(grid,r,t)
    faulted = any(e["type"]=="robot_stop" for e in r["events"])
    return {**row,"status":r["status"],"success":r["completed"]==r["total"],
            "cost":None,"makespan":None,"completed":r["completed"],
            "credited_completed":r["completed"],"total":r["total"],
            "energy_used":r["energy_used"],"ticks":r["ticks"],"verified_trace":True,
            "fault_injected":faulted,"diagnostic":diagnose(grid,s,t,case["energy"],r,h),
            "report":r}

def percentile(xs,q):
    if not xs:
        return None
    a=sorted(xs); k=(len(a)-1)*q; lo=math.floor(k); hi=math.ceil(k)
    return a[lo]+(a[hi]-a[lo])*(k-lo)

def paired_difference(values):
    """Mean paired difference and descriptive 95% percentile bootstrap interval."""
    if not values:
        return {"n":0,"mean":None,"ci95":None}
    rng=random.Random(9137); n=len(values)
    boots=[statistics.mean(rng.choices(values,k=n)) for _ in range(1000)]
    return {"n":n,"mean":statistics.mean(values),"ci95":[percentile(boots,.025),percentile(boots,.975)]}

def summarize(cases,mode):
    policies=POLICIES[mode];out={}
    for p in policies:
        rows=[next(r for r in c["runs"] if r["policy"]==p) for c in cases]
        solved=[r for r in rows if r["success"]]
        out[p]={"attempts":len(rows),"successes":len(solved),"timeouts":sum(r["timeout"] for r in rows),
                "verified_traces":sum(r["verified_trace"] for r in rows),
                "p50_ms":percentile([r["elapsed_ms"] for r in rows],.5),
                "p95_ms":percentile([r["elapsed_ms"] for r in rows],.95),
                "outcomes":dict(Counter(r["status"] for r in rows)),
                "diagnostics":dict(Counter(r["diagnostic"]["category"] for r in rows))}
        if mode=="planner":
            out[p].update(mean_solved_cost=statistics.mean(r["cost"] for r in solved) if solved else None,
                          mean_solved_makespan=statistics.mean(r["makespan"] for r in solved) if solved else None)
        else:
            out[p].update(credited_tasks=sum(r["credited_completed"] for r in rows),
                          total_tasks=sum(r["total"] for r in rows),
                          fault_injected=sum(r.get("fault_injected",False) for r in rows),
                          full_after_fault=sum(r["success"] and r.get("fault_injected",False) for r in rows))
    pairs=[{r["policy"]:r for r in c["runs"]} for c in cases]
    comparisons={}
    for other in policies[1:]:
        pp=[(x["cbs"],x[other]) for x in pairs]
        both=[(a,b) for a,b in pp if a["success"] and b["success"]]
        comp={"success_difference":paired_difference([int(a["success"])-int(b["success"]) for a,b in pp]),
              "elapsed_ms_difference":paired_difference([a["elapsed_ms"]-b["elapsed_ms"] for a,b in pp]),
              "both_successful":len(both),"cbs_only":sum(a["success"] and not b["success"] for a,b in pp),
              "other_only":sum(b["success"] and not a["success"] for a,b in pp)}
        if mode=="planner":
            comp["cost_difference_both_solved"]=paired_difference([a["cost"]-b["cost"] for a,b in both])
            comp["makespan_difference_both_solved"]=paired_difference([a["makespan"]-b["makespan"] for a,b in both])
        else:
            comp["credited_task_fraction_difference"]=paired_difference([(a["credited_completed"]-b["credited_completed"])/a["total"] for a,b in pp])
            comp["ticks_difference_both_completed"]=paired_difference([a["ticks"]-b["ticks"] for a,b in both])
            comp["energy_difference_both_completed"]=paired_difference([a["energy_used"]-b["energy_used"] for a,b in both])
        comparisons["cbs_minus_"+other]=comp
    return {"policies":out,"paired":comparisons}

def run():
    result={"schema_version":2,"python":sys.version.split()[0],"platform":platform.platform(),
            "deadline_seconds":LIMIT_SECONDS,"cbs_node_limit":NODE_LIMIT,"modes":{}}
    for mode in POLICIES:
        cases=[]
        for i,c in enumerate(generate(mode)):
            order=list(POLICIES[mode]);k=i%len(order);order=order[k:]+order[:k]
            c["runs"]=[attempt(c,p) for p in order]
            cases.append(c)
        strata=defaultdict(list)
        for c in cases:
            strata[f'{c["size"]}x{c["size"]}/{c["robots"]}robots/{c["density"]:.2f}walls'].append(c)
            strata[f'seed-{c["seed"]}'].append(c)
            if mode=="mission":strata["energy-"+c["energy_profile"]].append(c)
            elif c["crossing"]:strata["crossing"].append(c)
            else:strata["random-endpoints"].append(c)
        result["modes"][mode]={"cases":cases,"summary":summarize(cases,mode),
                               "held_out":summarize([c for c in cases if c["held_out"]],mode),
                               "strata":{k:summarize(v,mode) for k,v in sorted(strata.items())}}
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output",default="scale-v2-results.json")
    args=parser.parse_args();r=run()
    count=sum(len(c["runs"]) for m in r["modes"].values() for c in m["cases"])
    assert count==1080
    Path(args.output).write_text(json.dumps(r,separators=(",",":"))+"\n")
    summary={k:{"summary":v["summary"],"held_out":v["held_out"]} for k,v in r["modes"].items()}
    print("SCALE_V2="+json.dumps(summary,separators=(",",":")))
    print(f"{count} paired policy attempts retained")
