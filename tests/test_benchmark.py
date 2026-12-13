import unittest
from benchmark import generate,run,POLICIES
class BenchmarkTests(unittest.TestCase):
    def test_seed_reproducible(self):
        self.assertEqual(run(42,3),run(42,3))
    def test_seed_changes_cases(self):
        self.assertNotEqual(list(generate(1,3)),list(generate(2,3)))
    def test_paired_policy_summary(self):
        d=run(2026,4)
        for s in d["scenarios"]:
            self.assertEqual(tuple(r["policy"] for r in s["reports"]),POLICIES)
            self.assertTrue(all(r["total"]==len(s["tasks"]) for r in s["reports"]))
        for policy in POLICIES:
            q=d["summary"][policy]
            self.assertEqual(q["trials"],4)
            self.assertEqual(sum(q["outcomes"].values()),4)
            self.assertLessEqual(q["full_after_fault"],q["fault_injected"])
            self.assertLessEqual(q["tasks_completed"],q["tasks_total"])
    def test_bounds(self):
        for n in (0,61):
            with self.assertRaises(ValueError):list(generate(1,n))
    def test_robot_and_density_sweep(self):
        xs=list(generate(2026,24))
        self.assertEqual({len(x[2]) for x in xs},{2,3,4,5})
        self.assertEqual(len({x[-1] for x in xs}),3)
