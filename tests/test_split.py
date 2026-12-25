import unittest
from stage2.prepare import partition,datasets,guard
class SplitTests(unittest.TestCase):
    def test_split(self):
        dev,held=partition()
        self.assertEqual((len(dev),len(held),len(dev|held)),(479,53,532))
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
