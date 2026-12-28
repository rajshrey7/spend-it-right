import unittest
from datetime import timedelta
from src.planner.planner import allocate,verify,snapshot,dates,eligible,briefs

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.people={str(i):(30000+i,12000) for i in range(12)}
        self.people['star']=(1200000,300000)
        self.pool={ch:dict(hits=20,history=30,median=10,prob=[1,1,1],scores=[v,2*v,3*v],estimates=[[1,10,20],[2,20,40],[3,30,60]]) for ch,v in zip(self.people,list(range(1,13))+[10000])}
    def test_edits(self):
        for method in ['usual','followers']:
            for b in [1000000,600000,48000,120000,377567,750000,1000000]:
                plan=allocate(self.pool,self.people,b,method=method)
                orders={r['ch']:r['posts'] for r in plan['items']}
                self.assertEqual(verify(orders,self.people,b),plan['spent'])
                self.assertEqual(plan['left'],b-plan['spent'])
                self.assertEqual('star' in orders,b==1000000)
    def test_exclude(self):
        for method in ('followers','usual'):
            original=allocate(self.pool,self.people,1000000,method=method)
            self.assertIn('star',[r['ch'] for r in original['items']])
            edited=allocate(self.pool,self.people,1000000,['star'],method)
            self.assertNotIn('star',[r['ch'] for r in edited['items']])
    def test_empty_and_short(self):
        for n in (0,1,3):
            with self.assertRaisesRegex(ValueError,'4 creators'):
                allocate(dict(list(self.pool.items())[:n]),self.people,600000)
        with self.assertRaisesRegex(ValueError,'Budget too small for 4'):
            allocate(self.pool,self.people,47999)
    def test_limits(self):
        for b in (0,-1,0.5,True):
            with self.assertRaises(ValueError):allocate(self.pool,self.people,b)
        people={str(i):(1000000,300000) for i in range(5)}
        pool={k:self.pool[k] for k in people}
        with self.assertRaisesRegex(ValueError,'At most 2'):allocate(pool,people,2000000)
        people.update({str(i):(25000,12000) for i in range(3)})
        with self.assertRaisesRegex(ValueError,'35%'):allocate(pool,people,600000)
    def test_asof(self):
        day=dates[0]
        records=[(day-timedelta(days=i),str(i),i,'gaming','') for i in range(1,55)]
        changed=[(d,k,999999 if (day-d).days<7 else v,t,tags) for d,k,v,t,tags in records]+[(day,'same',10,'adult',''),(day+timedelta(days=1),'future',20,'gore','')]
        self.assertEqual(snapshot(records,day),snapshot(changed,day))
        self.assertEqual(eligible({'x':snapshot(records,day)},briefs['headset'])['x']['median'],11.5)
    def test_forced(self):
        plan=allocate(self.pool,self.people,48000,force='0')
        self.assertIn('0',[r['ch'] for r in plan['items']])
        with self.assertRaisesRegex(ValueError,'35%'):allocate(self.pool,self.people,600000,force='star')
