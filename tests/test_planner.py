import unittest
from itertools import product
from planner import Grid,cbs,prioritized,first_conflict,replan_after_stop,at

def oracle(grid,starts,goals,horizon):
    """Independent exhaustive paths on small maps; minimize sum of arrival times."""
    def paths(s,g):
        found=[]
        def visit(p):
            if p[-1]==g:found.append(p)
            if len(p)<=horizon:
                for q in grid.neighbors(p[-1]):visit(p+(q,))
        visit((s,));return found
    best=None
    for ps in product(*(paths(s,g) for s,g in zip(starts,goals))):
        valid=True
        for t in range(horizon+1):
            positions=[p[min(t,len(p)-1)] for p in ps]
            if len(set(positions))!=len(positions):valid=False;break
            if t:
                old=[p[min(t-1,len(p)-1)] for p in ps]
                if any(old[i]==positions[j] and old[j]==positions[i] for i in range(len(ps)) for j in range(i+1,len(ps))):valid=False;break
        if valid:
            cost=sum(len(p)-1 for p in ps);best=cost if best is None else min(best,cost)
    return best

class PlannerTests(unittest.TestCase):
    def test_single(self):
        r=cbs(Grid(4,4),[(0,0)],[(3,3)]);self.assertEqual((r.status,r.cost),("solved",6))
    def test_swap(self):
        r=cbs(Grid(3,2),[(0,0),(2,0)],[(2,0),(0,0)]);self.assertEqual(r.cost,6);self.assertIsNone(first_conflict(r.paths))
    def test_vertex(self):self.assertIsNotNone(first_conflict((((0,0),(1,0)),((2,0),(1,0)))))
    def test_edge(self):self.assertIsNotNone(first_conflict((((0,0),(1,0)),((1,0),(0,0)))))
    def test_persistent_goal(self):self.assertIsNotNone(first_conflict((((0,0),),((2,0),(1,0),(0,0)))))
    def test_disconnected(self):self.assertEqual(cbs(Grid(3,1,frozenset({(1,0)})),[(0,0)],[(2,0)]).status,"infeasible_within_horizon")
    def test_limit(self):self.assertEqual(cbs(Grid(3,2),[(0,0),(2,0)],[(2,0),(0,0)],node_limit=1).status,"search_limit")
    def test_invalid(self):
        with self.assertRaises(ValueError):cbs(Grid(2,2),[(0,0),(0,0)],[(1,0),(1,1)])
    def test_priority(self):
        r=prioritized(Grid(4,3),[(0,0),(3,0)],[(3,0),(0,0)],horizon=20);self.assertEqual(r.status,"solved");self.assertIsNone(first_conflict(r.paths))
    def test_replan(self):
        g=Grid(5,3);goals=[(4,1),(4,0)];r=cbs(g,[(0,1),(0,0)],goals)
        q=replan_after_stop(g,r.paths,goals,0,2);self.assertEqual(q.status,"solved");self.assertNotIn(at(r.paths[0],2),q.paths[0]);self.assertEqual(q.paths[0][-1],goals[1])
    def test_oracle(self):
        for grid,starts,goals,h in [
            (Grid(3,2),[(0,0),(2,0)],[(2,0),(0,0)],4),
            (Grid(3,2),[(0,0),(2,0)],[(1,0),(0,0)],4),
            (Grid(2,2),[(0,0),(1,1)],[(1,1),(0,0)],3),
            (Grid(3,1),[(0,0),(2,0)],[(2,0),(0,0)],4),
        ]:
            with self.subTest(starts=starts,goals=goals,h=h):
                expected=oracle(grid,starts,goals,h);r=cbs(grid,starts,goals,horizon=h)
                if expected is None:self.assertEqual(r.status,"infeasible_within_horizon")
                else:self.assertEqual((r.status,r.cost),("solved",expected))
    def test_replan_blocked_goal(self):
        g=Grid(3,2);starts=[(0,0),(2,0)];goals=[(2,0),(0,0)]
        p=cbs(g,starts,goals,horizon=12)
        self.assertEqual(p.status,"solved")
        self.assertEqual(replan_after_stop(g,p.paths,goals,0,0).status,"blocked_goal")
