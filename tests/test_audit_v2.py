import unittest
from planner import Grid
from audit_v2 import path_valid,allocation_reference,diagnose,audit
class AuditTests(unittest.TestCase):
    def test_oracle_and_baseline(self):
        r=audit()
        self.assertEqual(r["oracle"]["oracle_cases"],144)
        self.assertEqual(r["assignment_cases"],24)
        self.assertEqual(len(r["failures"]),16)
    def test_invalid_transition(self):
        self.assertFalse(path_valid(Grid(3,2),[(0,0)],[(2,0)],[[(0,0),(2,0)]],4))
    def test_unreachable(self):
        g=Grid(3,1,frozenset({(1,0)}))
        self.assertEqual(allocation_reference(g,[(0,0)],[(2,0)],[100]),(None,0,0))
    def test_energy(self):
        g=Grid(3,1)
        self.assertEqual(allocation_reference(g,[(0,0)],[(2,0)],[20]),(None,1,0))
