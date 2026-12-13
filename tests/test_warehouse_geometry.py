import unittest
from xml.etree import ElementTree as ET
from gazebo_sim.world import build_world,grid,STARTS,GOALS,WALLS,FOOTPRINT
from gazebo_sim.clearance import require_clearance,clearances

class WarehouseGeometryTests(unittest.TestCase):
    def test_world_matches_grid(self):
        w=ET.fromstring(build_world()).find("world")
        models={m.attrib["name"]:m for m in w.findall("model")}
        self.assertEqual(len([n for n in models if n.startswith("shelf_")]),len(WALLS))
        for i,(x,y) in enumerate(WALLS):
            pos=list(map(float,models[f"shelf_{i}"].findtext("pose").split()))
            self.assertEqual(pos[:2],[x+.5,y+.5])
        for i,s in enumerate(STARTS):
            self.assertEqual(list(map(float,models[f"robot_{i}"].findtext("pose").split()))[:2],[s[0]+.5,s[1]+.5])
            self.assertTrue(grid().free(s) and grid().free(GOALS[i]))
    def test_robot_collision_negative_control(self):
        with self.assertRaises(AssertionError):require_clearance([(1.,1.,0.),(1.1,1.,0.)])
    def test_shelf_collision_negative_control(self):
        with self.assertRaises(AssertionError):require_clearance([(1.5,4.5,0.),(3.5,.5,0.)])
    def test_wall_collision_negative_control(self):
        with self.assertRaises(AssertionError):require_clearance([(.1,1.,0.),(3.5,.5,0.)])
    def test_safe_geometry(self):
        self.assertGreaterEqual(min(require_clearance([(.5,1.5,0.),(2.5,.5,0.)]).values()),.10)
    def test_nonfinite(self):
        with self.assertRaises(ValueError):clearances([(float("nan"),0.,0.),(1.,1.,0.)])
    def test_model_has_real_wheel_joints(self):
        w=ET.fromstring(build_world()).find("world")
        for i in range(2):
            m=w.find(f"model[@name='robot_{i}']")
            self.assertEqual({j.attrib["type"] for j in m.findall("joint")},{"revolute","ball"})
            self.assertTrue(any("diff-drive" in p.attrib["filename"] for p in m.findall("plugin")))
