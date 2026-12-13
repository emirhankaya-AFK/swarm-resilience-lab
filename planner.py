"""Deterministic bounded multi-agent pathfinding; discrete four-connected grid."""
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from typing import NamedTuple

Cell = tuple[int, int]
Path = tuple[Cell, ...]

@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    walls: frozenset[Cell] = frozenset()

    def __post_init__(self):
        if not 1 <= self.width <= 100 or not 1 <= self.height <= 100:
            raise ValueError("Grid dimensions must be 1–100")
        if any(not (0 <= x < self.width and 0 <= y < self.height) for x,y in self.walls):
            raise ValueError("Wall outside grid")

    def free(self, p):
        return 0 <= p[0] < self.width and 0 <= p[1] < self.height and p not in self.walls

    def neighbors(self, p):
        x,y=p
        return tuple(q for q in ((x,y),(x+1,y),(x-1,y),(x,y+1),(x,y-1)) if self.free(q))

class Constraint(NamedTuple):
    agent: int
    time: int
    destination: Cell
    origin: Cell | None = None

class Conflict(NamedTuple):
    a: int
    b: int
    time: int
    a_from: Cell
    a_to: Cell
    b_from: Cell
    b_to: Cell

@dataclass(frozen=True)
class Result:
    status: str
    paths: tuple[Path,...] = ()
    expanded: int = 0
    @property
    def cost(self): return sum(len(p)-1 for p in self.paths)
    @property
    def makespan(self): return max((len(p)-1 for p in self.paths), default=0)

def distance(a,b): return abs(a[0]-b[0])+abs(a[1]-b[1])
def at(p,t): return p[min(t,len(p)-1)]

def validate(grid,starts,goals,horizon):
    if not 1 <= len(starts) == len(goals) <= 20: raise ValueError("Expected 1–20 start/goal pairs")
    if not 0 <= horizon <= 500: raise ValueError("Horizon must be 0–500")
    if len(set(starts))!=len(starts) or len(set(goals))!=len(goals): raise ValueError("Duplicate endpoints")
    if any(not grid.free(p) for p in (*starts,*goals)): raise ValueError("Invalid endpoint")

def astar(grid,start,goal,agent,constraints=(),horizon=100):
    """Shortest path in space-time, including waits and permanent goal occupancy."""
    vertices={(c.time,c.destination) for c in constraints if c.agent==agent and c.origin is None}
    edges={(c.time,c.origin,c.destination) for c in constraints if c.agent==agent and c.origin is not None}
    last_goal_block=max([t for t,p in vertices if p==goal]+[t for t,a,b in edges if a==b==goal]+[-1])
    if not grid.free(start) or not grid.free(goal) or (0,start) in vertices:return None
    root=(start,0); queue=[(distance(start,goal),0,root)];parents={root:None}
    while queue:
        _,_,state=heappop(queue);p,t=state
        if p==goal and t>=last_goal_block:
            path=[]
            while state is not None:path.append(state[0]);state=parents[state]
            return tuple(reversed(path))
        if t>=horizon:continue
        for q in grid.neighbors(p):
            nxt=(q,t+1)
            if nxt in parents or (t+1,q) in vertices or (t+1,p,q) in edges:continue
            parents[nxt]=state
            heappush(queue,(t+1+distance(q,goal),t+1,nxt))
    return None

def first_conflict(paths):
    for t in range(max(map(len,paths),default=0)):
        for a in range(len(paths)):
            for b in range(a+1,len(paths)):
                pa,pb=at(paths[a],t),at(paths[b],t)
                if pa==pb:return Conflict(a,b,t,pa,pa,pb,pb)
                if t and at(paths[a],t-1)==pb and at(paths[b],t-1)==pa:
                    return Conflict(a,b,t,pb,pa,pa,pb)
    return None

def cbs(grid,starts,goals,*,horizon=100,node_limit=2000):
    """Conflict-based search, minimizing sum of arrival times within bounds."""
    validate(grid,starts,goals,horizon)
    if not 1<=node_limit<=50000:raise ValueError("Invalid node limit")
    paths=tuple(astar(grid,s,g,i,horizon=horizon) for i,(s,g) in enumerate(zip(starts,goals)))
    if any(p is None for p in paths):return Result("infeasible_within_horizon")
    serial=count();queue=[];seen={frozenset()}
    def push(cs,ps):heappush(queue,(sum(len(p)-1 for p in ps),next(serial),cs,ps))
    push(frozenset(),paths);expanded=0
    while queue and expanded<node_limit:
        _,_,cs,ps=heappop(queue);expanded+=1;f=first_conflict(ps)
        if f is None:return Result("solved",ps,expanded)
        vertex=f.a_to==f.b_to
        for i,origin,dest in ((f.a,f.a_from,f.a_to),(f.b,f.b_from,f.b_to)):
            child=cs|{Constraint(i,f.time,dest,None if vertex else origin)}
            if child in seen:continue
            seen.add(child);new=astar(grid,starts[i],goals[i],i,child,horizon)
            if new is not None:push(child,ps[:i]+(new,)+ps[i+1:])
    return Result("search_limit" if queue else "infeasible_within_horizon",expanded=expanded)

def prioritized(grid,starts,goals,*,horizon=100):
    """Fixed-priority reservation baseline; incomplete."""
    validate(grid,starts,goals,horizon);paths=[]
    for i,(s,g) in enumerate(zip(starts,goals)):
        cs=[]
        for p in paths:
            for t in range(horizon+1):
                cs.append(Constraint(i,t,at(p,t)))
                if t:cs.append(Constraint(i,t,at(p,t-1),at(p,t)))
        q=astar(grid,s,g,i,cs,horizon)
        if q is None:return Result("priority_failure",expanded=i+1)
        paths.append(q)
    return Result("solved",tuple(paths),len(paths))

def replan_after_stop(grid,paths,goals,failed_agent,time,*,horizon=100,node_limit=2000):
    if not paths or len(paths)!=len(goals) or first_conflict(paths) is not None or not 0<=failed_agent<len(paths) or time<0:
        raise ValueError("Invalid plan or fault")
    blocked=at(paths[failed_agent],time)
    ids=[i for i in range(len(paths)) if i!=failed_agent]
    if not ids:return Result("solved")
    targets=[goals[i] for i in ids]
    if blocked in targets:return Result("blocked_goal")
    return cbs(Grid(grid.width,grid.height,grid.walls|{blocked}),[at(paths[i],time) for i in ids],targets,horizon=horizon,node_limit=node_limit)
