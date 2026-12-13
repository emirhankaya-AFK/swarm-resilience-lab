"""Post-process actual Gazebo sampled poses using an explicitly assumed power model."""
import json,math
from pathlib import Path
from energy import IDLE_W,ROLL_J_PER_M,TURN_J_PER_RAD

def estimate(trace):
    if len(trace)<2:raise ValueError("Need at least two timestamped samples")
    n=len(trace[0]["poses"]);sums=[{"idle_j":0.,"rolling_j":0.,"turning_j":0.} for _ in range(n)]
    if not n:raise ValueError("No robots")
    for old,new in zip(trace,trace[1:]):
        dt=(new["sim_ns"]-old["sim_ns"])/1e9
        if dt<=0 or dt>.5:raise ValueError("Invalid telemetry interval")
        if len(old["poses"])!=n or len(new["poses"])!=n:raise ValueError("Robot count changed")
        for i,(a,b) in enumerate(zip(old["poses"],new["poses"])):
            if not all(math.isfinite(x) for x in (*a[:3],*b[:3])):raise ValueError("Invalid pose")
            sums[i]["idle_j"]+=IDLE_W*dt
            sums[i]["rolling_j"]+=ROLL_J_PER_M*math.hypot(b[0]-a[0],b[1]-a[1])
            d=b[2]-a[2]
            sums[i]["turning_j"]+=TURN_J_PER_RAD*abs(math.atan2(math.sin(d),math.cos(d)))
    return [{**r,"total_j":sum(r.values())} for r in sums]

def main():
    trace=json.loads(Path("warehouse-stage4-evidence.json").read_text())["trace"]
    rows=estimate(trace)
    assert len(rows)==2 and len(trace)>=100
    duration=(trace[-1]["sim_ns"]-trace[0]["sim_ns"])/1e9
    for i,r in enumerate(rows):
        assert math.isclose(r["idle_j"],5*duration,rel_tol=1e-9)
        a,b=trace[0]["poses"][i],trace[-1]["poses"][i]
        assert r["rolling_j"]+1e-8>=40*math.hypot(b[0]-a[0],b[1]-a[1])
        assert r["total_j"]>0
    evidence={"model":"assumed power and pose-derived distance; not measured electrical power","samples":len(trace),"duration_s":duration,"robots":rows}
    Path("warehouse-energy-evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
    print("WAREHOUSE_ENERGY_ESTIMATE=PASS "+json.dumps(evidence))
if __name__=="__main__":main()
