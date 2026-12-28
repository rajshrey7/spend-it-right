import unittest
from src.intel.features import features,histories,plan_names,caption_names,clean
from src.intel.windows import np,settings,day,start,end,cal,stop,lag,cfg,split,correction_indices,mature,correction
from src.guard.prepare import guard
class Guards(unittest.TestCase):
    def test_replay_publication_probability_matches_frozen_planner(self):
        from src.intel.features import publication_counts
        from src.planner.planner import snapshot
        from datetime import date,timedelta
        d=date(2019,7,1)
        ages=[-1,0,1,2,3,4,5,6,7,8,27,28,28,56,84,112,113]
        rows=[(d-timedelta(days=a),str(i),1,'gaming','') for i,a in enumerate(ages)]
        counts=publication_counts(100-np.array(ages),100)
        self.assertEqual(counts,[9,2,1,1])
        self.assertEqual([sum(n>=k for n in counts)/4 for k in (1,2,3)],snapshot(rows,d)[2])
    def test_plan_uses_capped_expected_views_and_positive_penalty(self):
        from src.intel.spending import values,predict_slots
        scale={'edges':[1,2], 'S':[1.5,2,3]}
        q=np.log([.5,1,2])
        expected,lower=values(q,99,1.5,scale)
        self.assertEqual(expected,199)
        self.assertAlmostEqual(lower,49)
        x=[0]*16
        x[4]=1.5
        history={'c':dict(x=x,u=99,counts=[1,1,1,1])}
        row=predict_slots(history,[q],scale,.25)['c']
        self.assertAlmostEqual(row['upper'][0],199)
        self.assertAlmostEqual(row['scores'][0],expected-.25*(expected-lower))
        self.assertEqual(values(np.log([.01,.02,.03]),0,0,scale),(0,0))
        with self.assertRaises(ValueError):predict_slots(history,[q],scale,0)
    def test_cutoff_all_corrections(self):
        self.assertEqual(stop,day('2019-07-28'))
        self.assertEqual(cal,day('2019-07-08'))
        self.assertEqual(split(day('2019-06-09')),'train')
        self.assertEqual(split(start),'choice')
        self.assertEqual(split(end),'choice')
        self.assertEqual(split(cal),'calibration')
        d=np.arange(cal-1,day('2019-08-05')+1)
        self.assertEqual(d[correction_indices(d,day('2019-08-05'))].tolist(),list(range(cal,stop+1)))
        for t in range(stop+1,day('2019-08-05')+1):
            with self.assertRaises(ValueError):split(t)
        self.assertTrue(mature(start-7,start))
        self.assertFalse(mature(start-7,start,True))
        self.assertTrue(mature(start-8,start,True))
    def test_history(self):
        rows=[(i,str(i),i,'word','') for i in range(1,70)]
        def make(rs,n=10,plan=False,title=None):
            a,b=histories((np.array([r[0] for r in rs]),rs),50,n,plan)
            return np.array(features(a,b if n==10 else a,50,title))
        v=make(rows)
        self.assertEqual(v[0],np.log1p(43))
        self.assertEqual(make(rows,plan=True)[0],np.log1p(42))
        self.assertEqual(list(v[9:12]),[7,28,49])
        changed=[(d,key,999999 if d>43 else val,'future' if d>=50 else t,g) for d,key,val,t,g in rows]
        np.testing.assert_equal(make(changed),v)
        np.testing.assert_equal(make(rows,3),make(rows[40:43],3))
        np.testing.assert_equal(make(rows,title='title')[:len(plan_names)],v)
        self.assertNotEqual(make(rows,title='title')[-6],make(rows,title='much longer question?')[-6])
        self.assertEqual(clean('hello @identity https://example.org'),'hello')
        self.assertFalse(set(caption_names)&{'followers','id','ch','price','band','age','crawl_date'})
        self.assertEqual(len(caption_names),len(make(rows,title='hello')))
    def test_separation(self):
        with self.assertRaises(ValueError):guard({'bad'},{'bad'})
        a,b,c,d,e=map(day,settings['rehearsal'])
        self.assertTrue(a+lag<=b<=c and c+lag<=d<=e<cal)
        self.assertEqual(end+1,cal)
        self.assertEqual(stop+lag+1,day(cfg['cutoff']))
    def test_tail_order(self):
        q=np.zeros((9,3))
        self.assertEqual(correction(np.arange(9),q,True),[0,8])
        self.assertEqual(correction(np.arange(9),q),[7,7])
        with self.assertRaises(ValueError):correction(np.ones(2),q[:2],True)


    def test_volatility_and_missing_history(self):
        x=[(i,str(i),i,'topic','') for i in range(1,80)]
        a,b=histories((np.arange(1,80),x),50,10)
        vec=features(a,b,50)
        self.assertEqual(vec[7:9],[1,1])
        self.assertAlmostEqual(vec[4],np.quantile(np.log1p(np.arange(34,44)),.75)-np.quantile(np.log1p(np.arange(34,44)),.25))
        self.assertTrue(np.isnan(features(a[-3:],a[-3:],50)[3]))
        self.assertEqual(features(a,b,50,'gaming 42?')[-4:-2],[1,1])
    def test_future_residuals(self):
        from src.intel.spending import smear
        d=np.arange(0,60)
        rows=np.column_stack((d,d/10,d/50))
        take=mature(d,50,True)
        original=smear(rows[take],.99)
        rows[~take,2]=500
        self.assertEqual(smear(rows[take],.99),original)
        self.assertLess(original['last_label']+lag,50)
    def test_frozen_feature_set(self):
        from src.intel.fit import fit
        for col in ('channel','followers','id','ch','price','post_age','crawl_date','band'):
            with self.assertRaises(ValueError):fit(np.zeros((1,1)),np.ones(1),.5,15,[col])
    def test_exact_frozen_dates(self):
        self.assertEqual((start,end,cal,stop),tuple(day(x) for x in ['2019-06-10','2019-07-07','2019-07-08','2019-07-28']))
        self.assertEqual(day(settings['train_last']),start-1)
        self.assertEqual(cfg['seed'],42)
    def test_same_day_median_matches_frozen_order(self):
        from src.intel.features import ordered
        import statistics
        items=[(i,str(i),i*10,'t','') for i in range(1,10)]+[(10,'z',2,'t',''),(10,'a',500,'t','')]
        ordered_rows=ordered(items)
        kept,_=histories((np.array([p[0] for p in ordered_rows]),ordered_rows),17,10)
        self.assertEqual([r[1] for r in kept][-2:],['a','z'])
        self.assertEqual(statistics.median([r[2] for r in kept]),55)
    def test_text_isolation(self):
        rows=[(d,str(d),d,'review','') for d in range(1,90)]
        day0=66
        earlier,prior=histories((np.arange(1,90),rows),day0,10)
        copy=[(d,k,v,'hidden title' if d>=day0 else t,tags) for d,k,v,t,tags in rows]
        early,past=histories((np.arange(1,90),copy),day0,10)
        np.testing.assert_equal(features(earlier,prior,day0),features(early,past,day0))
        self.assertEqual(clean('UC'+'X'*22),'')
        for j in range(3):
            short=earlier[-3:]
            original=features(short,short,day0,'review')
            hidden=copy[:56]+short
            np.testing.assert_equal(original,features(hidden[-3:],hidden[-3:],day0,'review'))
    def test_creator_resampling(self):
        from src.intel.evaluate import ci_scores
        q=np.tile([-1.,0.,1.],(4,1))
        scores=ci_scores(np.array([1,1,1,2]),np.array([1.,1.,1.,3.]),dict(zero=q,model=q.copy()))
        self.assertEqual(scores['creators'],2)
        self.assertEqual(scores['model']['mae'],[1.5,1.,3.])
        self.assertEqual(scores['model']['baseline_minus_mae'],[0.,0.,0.])
    def test_no_calibration_self_score(self):
        a,b,c,s,e=map(day,settings['rehearsal'])
        select=set(range(start,a+1))
        reference=set(range(b,c+1))
        diag=set(range(s,e+1))
        final=set(range(cal,stop+1))
        self.assertEqual(len(final),21)
        self.assertTrue(select.isdisjoint(reference|diag|final))
        self.assertTrue(reference.isdisjoint(diag|final))
        self.assertTrue(diag.isdisjoint(final))
        self.assertEqual((min(diag),max(diag)),(day('2019-07-01'),day('2019-07-07')))
        self.assertEqual(len(diagnostic:=diag),7)
