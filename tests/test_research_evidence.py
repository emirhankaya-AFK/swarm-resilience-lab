import json,unittest
from pathlib import Path
from research_figures import render
class EvidenceTests(unittest.TestCase):
    def test_recorded_counts_and_figure(self):
        p=Path("docs/evidence");d=json.loads((p/"verified-summary.json").read_text())
        self.assertEqual(d["audit"]["oracle"]["oracle_cases"],144)
        self.assertEqual([d["scale"]["planner"]["summary"]["policies"][x]["successes"] for x in ("cbs","priority")],[87,132])
        self.assertEqual([d["scale"]["mission"]["summary"]["policies"][x]["successes"] for x in ("cbs","priority","stop")],[138,139,1])
        self.assertEqual(len(d["faults"]),3)
        self.assertEqual((p/"results.svg").read_text(),render(d))
    def test_report_links(self):
        p=Path("docs");s=(p/"academic-report.md").read_text()
        for f in ("source-ledger.md","evidence/verified-summary.json","evidence/results.svg"):
            self.assertIn(f,s);self.assertTrue((p/f).is_file())
