import time
import unittest
import signal
from unittest.mock import patch
from scale_v2 import DeadlineExceeded,generate,attempt,deadline_call,paired_difference,summarize,POLICIES

class ScaleTests(unittest.TestCase):
    def test_frozen_design(self):
        for mode,number in (("planner",180),("mission",240)):
            cases=list(generate(mode))
            self.assertEqual(len(cases),number)
            self.assertEqual(cases,list(generate(mode)))
            self.assertEqual({c["seed"] for c in cases},{2026,2027,2028})
            self.assertEqual({c["size"] for c in cases},{12,20,32})
            self.assertEqual(len({c["id"] for c in cases}),number)
            for c in cases:
                self.assertEqual(len(set(c["starts"])),c["robots"])
                self.assertEqual(len(set(c["goals"])),c["robots"])
                self.assertFalse(set(c["starts"]+c["goals"]) & set(c["walls"]))
        self.assertEqual(sum(len(list(generate(m)))*len(p) for m,p in POLICIES.items()),1080)
    def test_deadline(self):
        value,ms,timeout=deadline_call(lambda: time.sleep(.05),.005)
        self.assertIsNone(value);self.assertTrue(timeout);self.assertGreaterEqual(ms,0)
    def test_alarm_during_timer_disarm(self):
        real_setitimer=signal.setitimer
        original_handler=signal.getsignal(signal.SIGALRM)
        fired=False
        def late_alarm(which,seconds,*args):
            nonlocal fired
            value=real_setitimer(which,seconds,*args)
            if seconds==0 and not fired:
                fired=True
                raise DeadlineExceeded()
            return value
        with patch("scale_v2.signal.setitimer",side_effect=late_alarm):
            value,_,timed_out=deadline_call(lambda: "finished",1)
        self.assertTrue(fired)
        self.assertTrue(timed_out)
        self.assertIsNone(value)
        self.assertEqual(signal.getsignal(signal.SIGALRM),original_handler)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.,0.))
    def test_simple_fixed_goal(self):
        c={"size":5,"walls":[],"starts":[(0,0),(0,4)],"goals":[(4,0),(4,4)],
           "horizon":12,"mode":"planner","robots":2}
        for p in POLICIES["planner"]:
            r=attempt(c,p,1)
            self.assertTrue(r["success"]);self.assertTrue(r["verified_trace"])
            self.assertEqual(r["cost"],8)
    def test_paired_interval(self):
        x=paired_difference([2,2,2]);self.assertEqual(x,{"n":3,"mean":2,"ci95":[2,2]})
    def test_timeout_retained(self):
        rows=[{"policy":p,"success":False,"timeout":True,"verified_trace":False,"elapsed_ms":350,
               "status":"timeout","diagnostic":{"category":"wall_deadline"},"cost":None,"makespan":None}
              for p in POLICIES["planner"]]
        r=summarize([{"runs":rows}],"planner")
        self.assertEqual(r["policies"]["cbs"]["attempts"],1)
        self.assertEqual(r["policies"]["cbs"]["timeouts"],1)
        self.assertEqual(r["paired"]["cbs_minus_priority"]["cost_difference_both_solved"]["n"],0)
