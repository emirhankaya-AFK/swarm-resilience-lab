import unittest
from planner import Grid
from simulation import simulate
from experiments import SCENARIOS
class DiagnosticTests(unittest.TestCase):
    def test_assignment_failure(self):
        notes=[];r=simulate(Grid(4,2),[(0,0)],[(3,0)],[20],diagnostic_sink=notes)
        self.assertEqual(notes[-1]["stage"],"assignment")
        self.assertEqual(notes[-1]["status"],r["status"])
    def test_no_output_changes(self):
        for _,g,s,t,e,f in SCENARIOS:
            for policy in ("cbs","priority","stop"):
                notes=[];a=simulate(g,s,t,e,policy=policy,fault=f);b=simulate(g,s,t,e,policy=policy,fault=f,diagnostic_sink=notes)
                self.assertEqual(a,b);self.assertEqual(notes[-1]["status"],a["status"])
    def test_transfer_failure(self):
        _,g,s,t,e,f=SCENARIOS[-1];notes=[]
        r=simulate(g,s,t,e,fault=f,diagnostic_sink=notes)
        self.assertEqual(r["status"],"task_reassignment_infeasible")
        self.assertEqual(notes[-1]["stage"],"transfer_planning")
