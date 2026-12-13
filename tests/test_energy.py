import math,unittest
from planner import Grid
from energy import Battery,run_mission,verify_energy,MOVE_J
from energy_experiments import run
from gazebo_sim.energy_trace import estimate

class EnergyTests(unittest.TestCase):
    def test_reserve_exact(self):
        b=Battery(180);self.assertTrue(b.consume(60));self.assertEqual(b.energy,120)
        self.assertFalse(b.consume(1));self.assertEqual(b.energy,120)
    def test_charge_saturation(self):
        b=Battery(1190);self.assertEqual(b.charge(1,True),10);self.assertEqual(b.charge(10,True),0)
    def test_charge_requires_dock(self):
        b=Battery(200)
        with self.assertRaises(ValueError):b.charge(1,False)
        self.assertEqual(b.energy,200)
    def test_invalid_battery(self):
        for e in (119,1201,True,2.5):
            with self.assertRaises(ValueError):Battery(e)
    def test_reference_detour(self):
        g=Grid(8,3);r=run_mission(g,[(0,0)],[(7,0)],[300],(2,0))
        self.assertTrue(verify_energy(g,r))
        c=next(x for x in r["trace"] if x["kind"]=="charge")
        self.assertEqual((c["seconds"],c["delta_j"]),(51,1020))
        self.assertEqual(r["trace"][-1]["energy_j"],[900])
        self.assertEqual(r["time_s"],79)
    def test_shared_dock(self):
        r=run_mission(Grid(8,3),[(0,0),(0,2)],[(7,0),(7,2)],[360,360],(2,1))
        self.assertEqual([x["robot"] for x in r["trace"] if x["kind"]=="charge"],[0,1])
        self.assertTrue(all(x["status"]=="completed" for x in r["outcomes"]))
    def test_all_scenarios(self):self.assertEqual(len(run()),7)
    def test_tampered_energy(self):
        g=Grid(4,2);r=run_mission(g,[(0,0)],[(3,0)],[500],(1,0))
        r["trace"][1]["energy_j"][0]+=1
        with self.assertRaises(AssertionError):verify_energy(g,r)
    def test_telemetry_reference(self):
        rows=[{"sim_ns":i*250000000,"poses":[[i*.25,0,i*math.pi/8,0]]} for i in range(5)]
        r=estimate(rows)[0]
        self.assertAlmostEqual(r["total_j"],5+40+2*math.pi)
    def test_telemetry_invalid_clock(self):
        with self.assertRaises(ValueError):estimate([{"sim_ns":0,"poses":[[0,0,0]]}]*2)
    def test_occupied_dock_cannot_be_reused(self):
        r=run_mission(Grid(32,3),[(0,0),(2,0)],[(7,0),(31,2)],[300,120],(2,0))
        self.assertEqual(r["outcomes"],[{"robot":1,"status":"insufficient_capacity"},{"robot":0,"status":"dock_unavailable"}])
        self.assertEqual(len(r["trace"]),1)
        self.assertTrue(verify_energy(Grid(32,3),r))
    def test_occupied_dock_can_be_freed(self):
        r=run_mission(Grid(8,3),[(0,0),(2,0)],[(7,0),(7,2)],[300,120],(2,0))
        self.assertEqual([x["status"] for x in r["outcomes"]],["completed","completed"])
        self.assertEqual([x["robot"] for x in r["trace"] if x["kind"]=="charge"],[1,0])
        self.assertTrue(verify_energy(Grid(8,3),r))
