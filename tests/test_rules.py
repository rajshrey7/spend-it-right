import unittest,math
from src.ingest.rules import allowed,expected
class Checks(unittest.TestCase):
    def test_dates(self):
        self.assertTrue(allowed("2019-08-04 23:59:59"))
        for d in ("2019-08-05","2019-08-06",None,"2019-02-29",""):
            self.assertFalse(allowed(d))
    def test_views(self):
        self.assertAlmostEqual(expected(9,math.log(2),[0,100],math.log(3)),39)
        self.assertEqual(expected(0,-1,[0],1),0)
        self.assertAlmostEqual(expected(9,0,[-100],math.log(2)),4)
