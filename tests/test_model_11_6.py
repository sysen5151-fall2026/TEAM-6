"""Structure checks on the Innoslate export 11.6 (11.5 plus the integration sequence, X.8 and the divergence annotations of Chapter 13).

These check the file, not Innoslate: the export has not been imported yet, so Innoslate's own Intelligence report is still needed.
Run:  python -m unittest discover -s tests -t .
"""

import os
import sys
import unittest

from tests.test_model_10_9 import Model

ROOT = os.path.join(os.path.dirname(__file__), "..")
MODEL_DIR = os.path.join(ROOT, "docs", "model")
OLD = os.path.join(MODEL_DIR, "EcoCommute_11.5_C11-C12_analysis_risk.xml")
NEW = os.path.join(MODEL_DIR, "EcoCommute_11.6_C13_integration.xml")
sys.path.insert(0, os.path.join(ROOT, "docs", "ch13", "build"))
import data13 as D  # noqa: E402

STEPS = {s[0] for s in D.SEQUENCE}


class TestModel116(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = Model(OLD), Model(NEW)

    def test_nothing_was_removed_and_no_name_number_or_class_changed(self):
        for gid, e in self.old.by_gid.items():
            self.assertIn(gid, self.new.by_gid)
            n = self.new.by_gid[gid]
            for tag in ("name", "number", "schemaClassId"):
                self.assertEqual(e.findtext(tag), n.findtext(tag), (gid, tag))
            # a description may only grow, and the original text stays in front
            self.assertTrue((n.findtext("description") or "").startswith(e.findtext("description") or ""), gid)
        self.assertLessEqual(set(self.old.relationships), set(self.new.relationships))

    def test_ids_are_unique_and_every_relationship_points_at_an_entity_and_has_its_inverse(self):
        ids = [e.get("id") for e in self.new.entities]
        gids = [e.findtext("globalId") for e in self.new.entities]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(gids), len(set(gids)))
        pairs = {(s, t) for s, _, t in self.new.relationships}
        for s, _, t in self.new.relationships:
            self.assertIn(s, self.new.by_gid)
            self.assertIn(t, self.new.by_gid)
            self.assertIn((t, s), pairs)

    def test_the_integration_steps_are_the_data_file_steps_under_one_parent(self):
        self.assertEqual(self.new.targets("INT", "decomposed by", "Action"), STEPS)
        for sid, name, assets, ins, outs, ifs, stub in D.SEQUENCE:
            self.assertEqual(self.new.one(sid, "Action").findtext("name"), name)
            self.assertEqual(self.new.targets(sid, "performed by", "Action"), set(assets), sid)
            self.assertTrue(self.new.targets(sid, "satisfies", "Action"), sid)
            self.assertEqual({self.new.by_gid[t].findtext("name") for t in self.new.out[(self.new.gid(sid, "Action"), "generates")]}, set(outs), sid)
            self.assertEqual({self.new.by_gid[t].findtext("name") for t in self.new.out[(self.new.gid(sid, "Action"), "receives")]}, set(ins), sid)

    def test_the_timeline_of_the_parent_runs_the_steps_in_order(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(NEW).getroot()
        parent = next(e for e in root.iter("entity") if e.findtext("number") == "INT")
        gid_num = {e.findtext("globalId"): e.findtext("number") for e in root.iter("entity")}
        order = [gid_num[g.text] for g in parent.find("simulationData").iter("entityGlobalId")]
        self.assertEqual(order, [s[0] for s in D.SEQUENCE])

    def test_the_highest_risk_interface_is_exercised_first_by_its_own_parties(self):
        first = D.SEQUENCE[0]
        parties = set(next(i for i in D.INTERFACES if i[0] == D.HIGHEST_RISK)[3].replace(" ", "").split(","))
        self.assertEqual(set(first[2]), parties)
        self.assertIn(D.HIGHEST_RISK, first[5])
        self.assertEqual(D.interface_exposure()[0][0], D.HIGHEST_RISK)  # the register gives the same answer

    def test_x8_is_an_asset_related_to_c4_and_its_risks_with_a_conduit(self):
        self.assertEqual(self.new.one("X.8", "Asset").findtext("name"), "Local Model Server")
        self.assertTrue({"C.4", "2.1.10", "TR.4", "TR.17", "TR.19", "TR.20", "TR.21"} <= self.new.targets("X.8", "relates", "Asset"))
        self.assertEqual(self.new.targets("I-08", "connects to", "Conduit"), {"C.4", "X.8"})
        self.assertIn("0", self.new.targets("X.8", "decomposes", "Asset"))
        self.assertEqual(self.new.targets("I-08.0", "connects to", "Conduit"), {"C.0", "X.8"})

    def test_every_new_input_output_satisfies_a_requirement(self):
        added = [e for g, e in self.new.by_gid.items() if g not in self.old.by_gid and self.new.cls[e.findtext("schemaClassId")] == "Input/Output"]
        self.assertTrue(added)
        for e in added:
            self.assertTrue(self.new.out[(e.findtext("globalId"), "satisfies")], e.findtext("name"))

    def test_annotations_cover_exactly_the_divergence_records_and_stubs(self):
        marked = {}
        for g, e in self.new.by_gid.items():
            d = e.findtext("description") or ""
            old = self.old.by_gid.get(g)
            if old is not None and d != (old.findtext("description") or ""):
                marked[e.findtext("number")] = d[len(old.findtext("description") or ""):]
        for n, _, state in D.STUBS:
            self.assertIn("Implementation status (Chapter 13): " + state, marked[n], n)
        records = {x[0] for x in D.DIVERGENCES}
        seen = {r for text in marked.values() for r in records if "Divergence " + r + " " in text}
        self.assertEqual(seen, records)

    def test_divergence_records_agree_with_the_traceability_table(self):
        cited = {}
        for k, v in D.TRACE.items():
            for r in v[5]:
                cited.setdefault(r, set()).add(k)
        for x in D.DIVERGENCES:
            self.assertEqual(set(x[4]), cited.get(x[0], set()), x[0])
        for k in D.TRACE:
            self.assertEqual(len(self.new.by_number[k]), 1, k)


if __name__ == "__main__":
    unittest.main()
