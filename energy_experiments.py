import json
from pathlib import Path
from planner import Grid
from energy import run_mission,verify_energy

def run():
    cases=[
        ("direct",Grid(8,3),[(0,0)],[(7,0)],[700],(2,0),"completed"),
        ("charging_detour",Grid(8,3),[(0,0)],[(7,0)],[300],(2,0),"completed"),
        ("reserve_boundary",Grid(8,3),[(0,0)],[(7,0)],[240],(2,0),"completed"),
        ("dock_out_of_range",Grid(8,3),[(0,0)],[(7,0)],[239],(2,0),"dock_out_of_range"),
        ("two_robots_shared_dock",Grid(8,3),[(0,0),(0,2)],[(7,0),(7,2)],[360,360],(2,1),"completed"),
        ("blocked_dock",Grid(32,3),[(0,0),(2,0)],[(7,0),(31,2)],[300,120],(2,0),"dock_unavailable"),
        ("insufficient_capacity",Grid(32,1),[(0,0)],[(31,0)],[300],(1,0),"insufficient_capacity"),
    ]
    reports=[]
    for name,g,s,t,e,d,expected in cases:
        r=run_mission(g,s,t,e,d);verify_energy(g,r)
        assert r["outcomes"][-1]["status"]==expected,(name,r["outcomes"])
        reports.append({"name":name,"initial_j":e,"report":r})
    return reports
if __name__=="__main__":
    r=run();Path("energy-results.json").write_text(json.dumps(r,indent=2)+"\n")
    print("ENERGY_SCENARIOS=PASS "+json.dumps([{"name":x["name"],"outcomes":x["report"]["outcomes"],"charge_events":sum(t["kind"]=="charge" for t in x["report"]["trace"]),"final_j":x["report"]["trace"][-1]["energy_j"]} for x in r]))
