"""Deployment parity and synthetic visibility tests for the promoted Intel models."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from src.intel import boost, np, day
from src.planner.snapshot import state
from eval.release import intel


class Promoted(unittest.TestCase):
    def test_plan_visibility(self):
        rows=[(i,str(i),i+1,'example') for i in range(60)]
        before=state(rows,50)
        changed=[(i,k,v if i<43 else 999999,t if i<50 else 'future title')
                 for i,k,v,t in rows]
        after=state(changed,50)
        np.testing.assert_equal(before,after)
        self.assertEqual(len(before['x']),len(boost.columns('plan')))
        self.assertEqual(before['x'][-2:], [8,20])

    def test_synthetic_score_with_frozen_inference(self):
        from datetime import date, timedelta
        origin=date(2018,5,1)
        rows=[(origin+timedelta(days=i),str(i),100+i,'gaming title','[]','Gaming')
              for i in range(-50,1)]
        pools={'unseen':[({'creator':'fictional','index':50,'before':50,'post':'fixture'},44)]}
        models=intel.frozen()
        vectors=[]
        def infer(mode,x,size=10):
            vectors.append(np.asarray(x))
            return models['infer'](mode,x,size)
        def run():
            intel.score(pools,{'fictional':rows},dict(models,infer=infer))
        run()
        self.assertEqual(vectors[0].shape,(1,len(boost.columns('caption'))))
        self.assertEqual(vectors[1][0,12],3)
        rows[40]=(rows[40][0],'40',99999,'changed old title','[]','Gaming')
        run()
        np.testing.assert_array_equal(vectors[1],vectors[3])
        self.assertFalse(np.array_equal(vectors[0],vectors[2]))
        rows[-1]=(origin,'0',1234567,'gaming title','[]','Gaming')
        run()
        np.testing.assert_array_equal(vectors[2],vectors[4])

    def test_intervals_on_forward_week(self):
        result=json.loads(Path('reports/stage9/intel.json').read_bytes())
        for mode in ('caption','plan'):
            metrics=result[mode]['forward']['new']
            self.assertTrue(.75 < metrics['coverage'][0] < .85)
            self.assertLess(metrics['width'][0],3.0237)
