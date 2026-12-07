"""Tests for the data-structure based session store."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.analytics_storage import SessionStore, derive_tags

CLEAR = {"foreground_ratio": 0.1, "edge_density": 0.005, "asymmetry": 0.01, "border_irregularity": 0.1}
ODD = {"foreground_ratio": 0.1, "edge_density": 0.005, "asymmetry": 0.2, "border_irregularity": 0.4}
OK = {"label": 0, "label_name": "Clear", "probability": 0.02, "recapture": False}
BAD = {"label": 1, "label_name": "Re-check", "probability": 0.97, "recapture": False}


class StoreTests(unittest.TestCase):
    def make_store(self):
        s = SessionStore()
        b = s.begin_batch("demo")
        s.add_record("a.png", (256, 256), (100, 200), CLEAR, OK, batch_id=b)
        s.add_record("b.png", (320, 420), (100, 200), ODD, BAD, batch_id=b, extra_tags=["manual", "manual"])
        s.add_record("a.png", (256, 256), (100, 200), CLEAR, OK)
        return s

    def test_record_is_nested_dict_with_tuples_and_sets(self):
        r = self.make_store().records[1]
        self.assertIsInstance(r, dict)
        self.assertIsInstance(r["dimensions"], tuple)
        self.assertIsInstance(r["threshold_pair"], tuple)
        self.assertIsInstance(r["tags"], set)
        self.assertEqual(r["metrics"]["asymmetry"], 0.2)
        with self.assertRaises(TypeError):
            r["dimensions"][0] = 1                      # tuples are immutable

    def test_sets_deduplicate_tags_and_images(self):
        s = self.make_store()
        self.assertEqual(s.unique_images(), {"a.png", "b.png"})
        self.assertEqual(s.unique_tags(), {"clear-framing", "high-asymmetry", "irregular-border", "manual"})
        self.assertEqual(len(s.records[1]["tags"]), 3)

    def test_list_history_and_batches(self):
        s = self.make_store()
        self.assertEqual([r["id"] for r in s.records], [1, 2, 3])
        self.assertEqual(s.batches[0]["record_ids"], [1, 2])
        self.assertEqual(len(s.flagged()), 1)
        self.assertEqual(len(s.by_tag("clear-framing")), 2)
        self.assertEqual([r["id"] for r in s.latest(2)], [2, 3])

    def test_summary_loop_counts(self):
        sm = self.make_store().summary()
        self.assertEqual((sm["total"], sm["clear"], sm["flagged"], sm["recapture"]), (3, 2, 1, 0))
        self.assertAlmostEqual(sm["mean_probability"], (0.02 + 0.97 + 0.02) / 3)
        self.assertEqual(sm["tag_counts"]["clear-framing"], 2)
        self.assertEqual(SessionStore().summary()["mean_probability"], 0.0)

    def test_recapture_tag(self):
        res = {"label": 1, "label_name": "x", "probability": 1.0, "recapture": True}
        self.assertEqual(derive_tags(CLEAR, res), {"needs-recapture"})

    def test_json_round_trip_and_csv(self):
        s = self.make_store()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "log.json")
            s.save_json(path)
            loaded = SessionStore.load_json(path)
            s.export_csv(os.path.join(tmp, "log.csv"))
            self.assertTrue(os.path.getsize(os.path.join(tmp, "log.csv")) > 0)
        self.assertEqual(loaded.records[1]["tags"], s.records[1]["tags"])
        self.assertIsInstance(loaded.records[0]["dimensions"], tuple)
        self.assertEqual(loaded.unique_tags(), s.unique_tags())


if __name__ == "__main__":
    unittest.main()
