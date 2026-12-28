import unittest
from src.planner.portfolio import simulate,alternatives
from src.planner.plan import LIMITS,params,solve

class Portfolio(unittest.TestCase):
    def test_shared_publish_draw(self):
        h=dict(groups=[[1]],last='earlier',source='fixture',details={'C0001':dict(prob=[.5,.5,0],location=11,bucket=0)})
        result=simulate({'C0001':3},h)
        self.assertEqual((result['p10'],result['p90'],result['draws']),(0,20,2000))
        self.assertEqual(result,simulate({'C0001':3},h))
        h['details']['C0001']['prob']=[0,1,0]
        with self.assertRaises(ValueError):simulate({'C0001':3},h)

    def test_forced_alternatives_match_independent_solver(self):
        pool={str(i):dict(person=[100,12000],scores=[i,1.5*i,1.8*i]) for i in range(1,10)}
        for b in [48000,96000,120000]:
            for obj,path in alternatives(pool,b,LIMITS,['2'],'1',params['large']):
                self.assertIn('2',path)
                copy=dict(pool)
                k=path['1']
                copy['1']=dict(pool['1'],scores=[-1e9]*(k-1)+[pool['1']['scores'][k-1]])
                actual=solve(copy,b,LIMITS,['1','2'])
                self.assertAlmostEqual(obj,sum(copy[ch]['scores'][n-1] for ch,n in actual.items()))
