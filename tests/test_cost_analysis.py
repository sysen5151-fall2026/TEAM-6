"""Requirement 2.3.1 (cost within the $750,000 baseline), verified by analysis.

The Chapter 11 cost model is read and compared with the baseline. This checks the one component the team costed (the selected
alternative of the plan path, against the share of the system baseline given to the reference-data subsystem); a whole-system cost
is a sponsor review at each stage gate.
"""
import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "docs" / "ch11" / "data" / "analysis.json"


class TestCostAnalysis(unittest.TestCase):
    def test_the_selected_alternative_costs_less_than_its_share_and_the_baseline(self):
        a = json.loads(DATA.read_text(encoding="utf-8"))
        selected = a["selected"] if isinstance(a["selected"], str) else a["selected"].get("id", a["selected"].get("alternative"))
        cost = a["lcc"][selected]["total"]
        share = a["budget"]["C.0.2 Reference Data Subsystem share"]
        baseline = a["budget"]["System baseline"]
        self.assertGreater(cost, 0)
        self.assertLessEqual(cost, share)
        self.assertLessEqual(share, baseline)
        self.assertEqual(baseline, 750000)


if __name__ == "__main__":
    unittest.main()
