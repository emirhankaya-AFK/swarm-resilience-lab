import unittest
from fault_supervisor import Supervisor
class FaultTests(unittest.TestCase):
    def ready(self):
        s=Supervisor();s.motor(True);s.sensor(1.);s.heartbeat(1.)
        self.assertTrue(s.reset(1.));return s
    def test_startup(self):
        s=Supervisor();self.assertEqual(s.command(1.,.2,0),(0,0));self.assertFalse(s.reset(1.))
    def test_motor_latch(self):
        s=self.ready();s.motor(False);self.assertEqual(s.command(1.1,.2,0),(0,0));self.assertEqual(s.reason,"motor")
        s.motor(True);self.assertEqual(s.command(1.2,.2,0),(0,0));self.assertTrue(s.reset(1.2));self.assertEqual(s.command(1.2,.2,0),(.2,0))
    def test_sensor_stale(self):
        s=self.ready();s.heartbeat(1.36);self.assertEqual(s.command(1.36,.2,0),(0,0));self.assertEqual(s.reason,"sensor");self.assertFalse(s.reset(1.36))
        s.sensor(1.36);self.assertTrue(s.reset(1.36))
    def test_communication_stale(self):
        s=self.ready();s.sensor(1.36);self.assertEqual(s.command(1.36,.2,0),(0,0));self.assertEqual(s.reason,"communication")
        s.heartbeat(1.36);self.assertTrue(s.reset(1.36))
    def test_future_and_invalid_commands(self):
        s=self.ready();s.sensor(2.);self.assertEqual(s.command(1.1,.2,0),(0,0));self.assertFalse(s.reset(1.1))
        s.sensor(1.1);self.assertTrue(s.reset(1.1));self.assertEqual(s.command(1.1,float("nan"),0),(0,0))
    def test_limits(self):
        s=self.ready();self.assertEqual(s.command(1.,2,-9),(.36,-1.25))
    def test_multiple_faults(self):
        s=self.ready();s.motor(False);self.assertEqual(set(s.faults(2.)),{"motor","sensor","communication"});self.assertFalse(s.reset(2.))
