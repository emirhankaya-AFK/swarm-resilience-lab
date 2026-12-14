import unittest
from reproduce_evidence import compare
class ReproductionTests(unittest.TestCase):
    def test_only_timing_ignored(self):
        compare({"status":"solved","elapsed_ms":1,"trace":[{"energy":10}]},{"status":"solved","elapsed_ms":2,"trace":[{"energy":10}]},"test")
    def test_timeout_not_ignored(self):
        with self.assertRaises(AssertionError):compare({"status":"timeout"},{"status":"solved"},"test")
    def test_trace_not_ignored(self):
        with self.assertRaises(AssertionError):compare({"trace":[{"energy":10}]},{"trace":[{"energy":11}]},"test")
