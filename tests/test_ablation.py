import unittest,json
from pathlib import Path
from stage7.ablate import plant

class ReplayChecks(unittest.TestCase):
    def test_development_only(self):
        with self.assertRaises(ValueError):plant({},[],100)
    def test_pairs(self):
        obj=json.loads(Path('reports/stage8/ablation.json').read_text())
        self.assertEqual(len(obj['rows']),60)
        for ds,manifest in obj['plants'].items():
            self.assertIn(manifest['seed'],range(100))
            self.assertEqual(len(manifest['planted']),round(.2*manifest['clean_eligible']))
            for b in (600000,1000000):
                rows=[r for r in obj['rows'] if r['date']==ds and r['budget']==b]
                self.assertEqual(sum(r['stress'] for r in rows),2)
                self.assertEqual(len(rows),6)
                for r in rows:
                    self.assertLessEqual(r['spent'],b)
                    if not r['stress']:
                        self.assertLess(r['latest_label'],ds)
                        self.assertEqual(r['draws'],2000)
                        self.assertLessEqual(r['p10'],r['p90'])
