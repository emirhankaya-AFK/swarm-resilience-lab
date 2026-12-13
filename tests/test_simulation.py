import unittest
from itertools import permutations
from planner import Grid
from simulation import assign,distances,simulate,verify
from experiments import SCENARIOS,run
class SimulationTests(unittest.TestCase):
    def test_assignment_reference(self):
        for _,g,s,t,e,_ in SCENARIOS:
            d=[distances(g,p) for p in s]
            feasible=[(sum(d[i][t[j]] for i,j in enumerate(p)),p) for p in permutations(range(len(s))) if all(t[j] in d[i] and d[i][t[j]]*10+10<=e[i] for i,j in enumerate(p))]
            self.assertEqual(assign(g,s,t,e),min(feasible)[1] if feasible else None)
    def test_recovery(self):
        _,g,s,t,e,f=SCENARIOS[0];r=simulate(g,s,t,e,fault=f)
        self.assertEqual((r["status"],r["completed"]),("completed",2));self.assertTrue(verify(g,r,t));self.assertIn("task_reassigned",[ev["type"] for ev in r["events"]])
    def test_stop(self):
        _,g,s,t,e,f=SCENARIOS[0];r=simulate(g,s,t,e,policy="stop",fault=f)
        self.assertEqual((r["status"],r["completed"]),("fault_stop",0));self.assertTrue(verify(g,r,t))
    def test_low_energy(self):
        _,g,s,t,e,f=SCENARIOS[-1];r=simulate(g,s,t,e,fault=f)
        self.assertEqual((r["status"],r["completed"]),("task_reassignment_infeasible",1));self.assertTrue(verify(g,r,t))
    def test_normal(self):
        _,g,s,t,e,_=SCENARIOS[0];r=simulate(g,s,t,e);self.assertEqual(r["completed"],2);self.assertTrue(verify(g,r,t))
    def test_invalid_policy(self):
        _,g,s,t,e,_=SCENARIOS[0]
        with self.assertRaises(ValueError):simulate(g,s,t,e,policy="invalid")
    def test_no_survivors(self):
        g=Grid(3,2);r=simulate(g,[(0,0)],[(2,0)],[100],fault=(0,0));self.assertEqual(r["status"],"no_survivors");self.assertTrue(verify(g,r))
    def test_assignment_infeasible(self):
        g=Grid(4,2);r=simulate(g,[(0,0)],[(3,0)],[20]);self.assertEqual(r["status"],"assignment_infeasible");self.assertTrue(verify(g,r))
    def test_repeatable(self):
        a=run();self.assertEqual(a,run());self.assertEqual(sum(len(s["reports"]) for s in a["scenarios"]),12)
    def test_tampered_trace(self):
        _,g,s,t,e,f=SCENARIOS[0];r=simulate(g,s,t,e,fault=f)
        r["trace"][1]["positions"][0]=r["trace"][1]["positions"][1]
        with self.assertRaises(AssertionError):verify(g,r,t)
    def test_reserve_violation(self):
        _,g,s,t,e,f=SCENARIOS[0];r=simulate(g,s,t,e,fault=f)
        r["trace"][-1]["energy"][1]=0
        with self.assertRaises(AssertionError):verify(g,r,t)
