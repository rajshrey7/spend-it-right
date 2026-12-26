import unittest
from eval.baselines.baselines import fit_history,risk_plan,popular,dates,timedelta,jump,topic_hits,Counter,params,window

class Baselines(unittest.TestCase):
    def test_history(self):
        day=dates[0]
        rows=[(day-timedelta(days=i),str(i),i,True,False,'x') for i in range(1,31)]
        self.assertEqual(fit_history(rows,day),list(range(7,17)))
        self.assertEqual(fit_history(rows+[(day,'future',1000000,False,True,'y')],day),fit_history(rows,day))
    def test_limits(self):
        people={str(i):(1000000+i,300000) for i in range(4)}
        people.update({str(i):(11000+i,12000) for i in range(4,30)})
        for b in params['budgets']:
            for p in [popular(people,b),risk_plan(people,{x:[1,2,3] for x in people},b)]:
                self.assertLessEqual(sum(people[k][1]*n for k,n in p.items()),b)
                self.assertGreaterEqual(len(p),4)
                self.assertLessEqual(sum(people[k][0]>=1000000 for k in p),2)
                self.assertTrue(all(n<=3 and n*people[k][1]<=b*.35 for k,n in p.items()))
    def test_jump(self):
        # Keep the original 2,2,10,8,2 pair test with the required earlier history.
        rows=[(dates[0]+timedelta(days=i),str(i),v) for i,v in enumerate([2]*16+[2,2,10,8,2])]
        self.assertEqual(jump(rows),4)
    def test_jump_prefix_is_causal(self):
        from src.guard.usual import rolling
        from eval.baselines.baselines import audit
        history=[(dates[0]+timedelta(days=i),str(i),2) for i in range(10)]
        pair=[(dates[0]+timedelta(days=i),str(i),v) for i,v in [(16,10),(17,8)]]
        later=[(dates[0]+timedelta(days=i),str(i),100000) for i in range(18,42)]
        rows=history+pair
        self.assertEqual(list(rolling(rows+later,7))[:2],[(pair[0],2),(pair[1],2)])
        self.assertEqual(jump(rows),4)
        self.assertEqual(jump(history+pair[:1]),0)
        with self.assertRaises(ValueError):audit({},draws_count=101)

    def test_topics(self):
        t=dates[0]
        words=[str(i) for i in range(80)]
        counts={t-window:Counter({k:10 for k in words})}
        first=topic_hits(words,counts,t)
        counts[t]=Counter({'79':1000})
        second=topic_hits(words,counts,t)
        self.assertEqual(first['predicted'],second['predicted'])
        self.assertNotEqual(first['fastest'],second['fastest'])
    def test_incomplete_history_does_not_get_a_score(self):
        from eval.baselines.baselines import plans,cfg
        from unittest.mock import patch
        day=dates[0]
        rows=[(day-timedelta(days=i),str(i),i,True,False,'gaming') for i in range(1,11)]
        people={str(i):(25000,12000) for i in range(10)}
        with patch.dict(cfg,warning=1):
            result=plans(people,{k:rows for k in people},day,-1,1)
        self.assertEqual(result['eligible'],10)
        for budget in params['budgets']:
            self.assertNotIn('views',result[budget]['usual'])
            self.assertEqual(result[budget]['followers']['creators'],10)
    def test_burst_does_not_hide_older_visible_posts(self):
        from eval.baselines.baselines import params,cfg,visibility
        day=dates[0]
        burst=[(day-timedelta(days=1),str(i),100000,True,False,'games') for i in range(cfg['history'])]
        prior=[(day-timedelta(days=visibility['lag']+i),str(i),i,False,True,'other') for i in range(14)]
        self.assertEqual(fit_history(burst,day),[])
        self.assertEqual(fit_history(burst+prior,day),list(range(params['usual'])))
        self.assertEqual(fit_history(burst+prior[:4],day),[0,1,2,3])
        self.assertIsNone(fit_history([(d,key,v,False,True,cat) for d,key,v,t,a,cat in burst]+prior,day))
