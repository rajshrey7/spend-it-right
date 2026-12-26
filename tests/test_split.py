import unittest
from src.guard.prepare import partition,datasets,guard
class SplitTests(unittest.TestCase):
    def test_split(self):
        dev,held=partition()
        import json
        from pathlib import Path
        cohort=json.loads(Path('outputs/acceptance.json').read_text())['metrics']['creators']
        self.assertGreaterEqual(cohort,300)
        n=round(cohort*0.1)
        self.assertEqual((len(dev),len(held),len(dev|held)),(cohort-n,n,cohort))
        self.assertTrue(dev.isdisjoint(held))

    def test_no_held_out_in_any_partition(self):
        dev,held=partition()
        groups=datasets()
        self.assertEqual(set(groups),{'training','tuning','calibration'})
        for name,rows in groups.items():
            with self.subTest(partition=name):
                self.assertTrue(rows)
                self.assertFalse(held.intersection(rows))
                self.assertTrue(set(rows)<=dev)
                with self.assertRaises(ValueError):
                    guard(set(rows)|{min(held)},held)
