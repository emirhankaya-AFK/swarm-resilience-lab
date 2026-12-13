"""Deterministic simulated battery and exclusive charging-station mission model.

All energy is in joules, time in seconds, distance in metres. No hardware control.
"""
from dataclasses import dataclass
from planner import Grid, astar

IDLE_W=5
ROLL_J_PER_M=40
TURN_J_PER_RAD=4
MOVE_SECONDS=4
MOVE_J=IDLE_W*MOVE_SECONDS+ROLL_J_PER_M
CHARGER_W=25
NET_CHARGE_W=CHARGER_W-IDLE_W
CAPACITY_J=1200
RESERVE_J=120

@dataclass
class Battery:
    energy: int
    capacity: int=CAPACITY_J
    reserve: int=RESERVE_J
    def __post_init__(self):
        if any(type(x) is not int for x in (self.energy,self.capacity,self.reserve)):
            raise ValueError("Use integer joules")
        if not 0<=self.reserve<self.capacity<=1000000 or not self.reserve<=self.energy<=self.capacity:
            raise ValueError("Invalid capacity, reserve or energy")
    def consume(self,joules):
        if type(joules) is not int or joules<0:raise ValueError("Invalid consumption")
        if self.energy-joules<self.reserve:return False
        self.energy-=joules
        return True
    def charge(self,seconds,docked):
        if type(seconds) is not int or not 0<=seconds<=1000000:raise ValueError("Invalid duration")
        if docked is not True:raise ValueError("Charging requires occupied dock")
        added=min(self.capacity-self.energy,NET_CHARGE_W*seconds)
        self.energy+=added
        return added

def route(grid,start,target,blocked):
    if start==target:return (start,)
    if target in blocked:return None
    g=Grid(grid.width,grid.height,grid.walls|frozenset(blocked))
    return astar(g,start,target,0,horizon=100)

def run_mission(grid,starts,goals,initial,dock):
    """Sequential mission scheduling; parked robots are powered off.

    One robot travels at a time. Reserve is maintained at every step. Other
    robots are static obstacles, including occupants of the exclusive dock.
    A charging detour is selected before leaving when direct travel cannot
    retain reserve. No globally optimal charging schedule is claimed.
    """
    n=len(starts)
    if not 1<=n==len(goals)==len(initial)<=8:raise ValueError("Invalid fleet size")
    if len(set(starts))!=n or len(set(goals))!=n:raise ValueError("Duplicate endpoints")
    if not grid.free(dock) or dock in goals or any(not grid.free(p) for p in (*starts,*goals)):raise ValueError("Invalid endpoint or dock")
    batteries=[Battery(e) for e in initial];positions=list(starts);records=[];outcomes=[];time=0
    def log(i,kind,seconds,delta):
        nonlocal time
        time+=seconds
        records.append({"robot":i,"kind":kind,"seconds":seconds,"time_s":time,
                        "positions":list(positions),"energy_j":[b.energy for b in batteries],"delta_j":delta})
    log(None,"initial",0,0)
    # Give any robot initially occupying the dock first opportunity to leave.
    order=sorted(range(n),key=lambda i:(positions[i]!=dock,i))
    for i in order:
        b=batteries[i];blocked=set(positions)-{positions[i]}
        direct=route(grid,positions[i],goals[i],blocked)
        if direct is None:
            outcomes.append({"robot":i,"status":"goal_blocked"});continue
        def cost(p):return MOVE_J*(len(p)-1)
        def walk(p):
            for q in p[1:]:
                if not b.consume(MOVE_J):raise AssertionError("Preflight energy budget violated")
                positions[i]=q;log(i,"move",MOVE_SECONDS,-MOVE_J)
        if b.energy-cost(direct)>=b.reserve:
            walk(direct);outcomes.append({"robot":i,"status":"completed"});continue
        to_dock=route(grid,positions[i],dock,blocked)
        from_dock=route(grid,dock,goals[i],blocked) if dock not in blocked else None
        if to_dock is None or from_dock is None:
            outcomes.append({"robot":i,"status":"dock_unavailable"});continue
        if b.energy-cost(to_dock)<b.reserve:
            outcomes.append({"robot":i,"status":"dock_out_of_range"});continue
        if b.capacity-cost(from_dock)<b.reserve:
            outcomes.append({"robot":i,"status":"insufficient_capacity"});continue
        walk(to_dock)
        assert positions[i]==dock and positions.count(dock)==1
        seconds=(b.capacity-b.energy+NET_CHARGE_W-1)//NET_CHARGE_W
        added=b.charge(seconds,True);log(i,"charge",seconds,added)
        walk(from_dock);outcomes.append({"robot":i,"status":"completed"})
    return {"trace":records,"outcomes":outcomes,"dock":dock,"goals":list(goals),"time_s":time}

def verify_energy(grid,report):
    """Independent conservation, dock occupancy, motion and reserve checks."""
    trace=report["trace"];dock=report["dock"];goals=report["goals"]
    assert trace and trace[0]["kind"]=="initial" and trace[0]["time_s"]==0
    for k,row in enumerate(trace):
        p,e=row["positions"],row["energy_j"]
        assert len(p)==len(e) and len(set(p))==len(p)
        assert all(grid.free(q) for q in p)
        assert all(RESERVE_J<=j<=CAPACITY_J for j in e)
        if not k:continue
        old=trace[k-1];i=row["robot"];seconds=row["seconds"]
        assert 0<=i<len(p) and row["time_s"]==old["time_s"]+seconds
        assert all(p[j]==old["positions"][j] and e[j]==old["energy_j"][j] for j in range(len(p)) if j!=i)
        delta=e[i]-old["energy_j"][i]
        assert row["delta_j"]==delta
        if row["kind"]=="move":
            assert abs(p[i][0]-old["positions"][i][0])+abs(p[i][1]-old["positions"][i][1])==1
            assert seconds==4 and delta==-60
        elif row["kind"]=="charge":
            assert p==old["positions"] and p[i]==dock and p.count(dock)==1
            assert seconds>=0 and delta==min(1200-old["energy_j"][i],20*seconds)
        else:raise AssertionError("Unknown event")
    assert report["time_s"]==trace[-1]["time_s"]
    assert sorted(x["robot"] for x in report["outcomes"])==list(range(len(goals)))
    for r in report["outcomes"]:
        if r["status"]=="completed":assert trace[-1]["positions"][r["robot"]]==goals[r["robot"]]
    return True
