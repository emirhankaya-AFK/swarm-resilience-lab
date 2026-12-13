import math
import unittest
from xml.etree import ElementTree as ET
from gazebo_sim.sensor_math import relative_pose,pose_error,ray_index
from gazebo_sim.world import build_world
class SensorMathTests(unittest.TestCase):
    def test_relative_translation_rotation(self):
        p=relative_pose((2,3,math.pi/2),(2,5,math.pi))
        self.assertAlmostEqual(p[0],2);self.assertAlmostEqual(p[1],0);self.assertAlmostEqual(p[2],math.pi/2)
    def test_wrap_error(self):
        self.assertAlmostEqual(pose_error((0,0,math.pi-.01),(0,0,-math.pi+.01))[1],.02)
    def test_ray_indices(self):
        self.assertEqual(ray_index(-math.pi,math.pi/180,361,0),180)
        self.assertEqual(ray_index(-math.pi,math.pi/180,361,math.pi),360)
    def test_invalid_ray(self):
        with self.assertRaises(ValueError):ray_index(0,0,1,0)
    def test_sensor_world_opt_in(self):
        plain=ET.fromstring(build_world());instrumented=ET.fromstring(build_world(True))
        self.assertEqual(len(plain.findall(".//sensor")),0)
        self.assertEqual(len(instrumented.findall(".//sensor[@type='gpu_lidar']")),2)
        self.assertEqual(len(instrumented.findall(".//plugin[@filename='gz-sim-joint-state-publisher-system']")),2)
        for s in instrumented.findall(".//sensor"):
            self.assertEqual(s.findtext("ray/scan/horizontal/samples"),"361")
            self.assertEqual(s.findtext("update_rate"),"10")
    def test_rounded_wheel_contact_preserves_radius_and_envelope(self):
        from gazebo_sim.world import WHEEL_RADIUS,WHEEL_SEPARATION,FOOTPRINT
        w=ET.fromstring(build_world(True))
        for name in ("left_wheel","right_wheel"):
            for link in w.findall(f".//link[@name='{name}']"):
                self.assertEqual(float(link.findtext("collision/geometry/sphere/radius")),WHEEL_RADIUS)
                self.assertEqual(float(link.findtext("visual/geometry/cylinder/radius")),WHEEL_RADIUS)
        self.assertLessEqual(WHEEL_SEPARATION/2+WHEEL_RADIUS,FOOTPRINT+1e-12)
