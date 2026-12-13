import unittest
from external_benchmark import parse_map,parse_scenario
class ExternalTests(unittest.TestCase):
    def test_map(self):
        g=parse_map("type octile\nheight 2\nwidth 3\nmap\n.@.\n...\n")
        self.assertEqual((g.width,g.height),(3,2));self.assertFalse(g.free((1,0)))
    def test_scenario(self):
        g=parse_map("type octile\nheight 2\nwidth 3\nmap\n...\n...\n")
        self.assertEqual(parse_scenario("version 1\n0 test.map 3 2 0 0 2 1 2.4\n",g,"test"),[((0,0),(2,1))])
        with self.assertRaises(ValueError):parse_scenario("version 1\n0 test.map 4 2 0 0 2 1 2.4\n",g,"test")
    def test_bad_map(self):
        with self.assertRaises(ValueError):parse_map("type octile\nheight 2\nwidth 3\nmap\n..\n...\n")
