import unittest
from datetime import date,timedelta
from src.trend.scout import history_activity,np
from src.audit.auditor import signals
from src.trend.data import tags

class Stage6Guards(unittest.TestCase):
    def test_boxcar_edges_and_duration(self):
        from src.audit.auditor import local_lift
        days=np.arange(100)
        def scan(start,count,height):
            values=np.zeros(100)
            values[start:start+count]=height
            return local_lift(days,values)
        self.assertEqual(scan(42,1,12),0)
        self.assertGreater(scan(42,14,np.log(5)),scan(42,2,12))
        for pos in (0,86):
            self.assertGreater(scan(pos,14,3),scan(pos,14,1))
    def test_sustained_local_lift(self):
        from src.audit.auditor import local_lift
        days=np.arange(180)
        growth=3+.01*days
        single=growth.copy(); single[90]+=8
        planted=growth.copy(); planted[80:94]+=np.log(5)
        self.assertEqual(local_lift(days,growth),0)
        self.assertGreater(local_lift(days,planted),local_lift(days,single))

    def test_title_signal_agrees_with_original(self):
        from src.audit.auditor import original_signals
        lo=date(2018,1,1);hi=lo+timedelta(days=90)
        rows=[(lo+timedelta(days=i),str(i),12,'snow' if i<85 else 'moon') for i in range(90)]
        self.assertEqual(original_signals(rows,lo,hi)[2],signals(rows,lo,hi)[2])
    def test_history_ends_before_origin(self):
        c=np.arange(200).reshape(100,2)
        before=history_activity(c,c,70)
        c[70:]=123456
        for x,y in zip(before,history_activity(c,c,70)):np.testing.assert_array_equal(x,y)
        self.assertEqual(before[1][0],sum(range(84,140,2)))

    def test_boundary_and_internal_gaps(self):
        start=date(2018,1,1)
        rows=[(start+timedelta(days=i),str(i),20,'car race') for i in range(90)]
        end=start+timedelta(days=90)
        base=signals(rows,start,end)[1]
        for removed in [rows[30:],rows[:-30],rows[:30]+rows[60:]]:
            self.assertGreater(signals(removed,start,end)[1],base)

    def test_title_shift_and_spike(self):
        start=date(2018,1,1)
        rows=[(start+timedelta(days=i),str(i),50,'car race') for i in range(90)]
        end=start+timedelta(days=90)
        normal=signals(rows,start,end)
        swap=rows[:-5]+[(r[0],r[1],r[2],'green forest') for r in rows[-5:]]
        spike=[(r[0],r[1],250 if 30<=i<44 else 50,r[3]) for i,r in enumerate(rows)]
        self.assertGreater(signals(swap,start,end)[2],normal[2])
        self.assertGreater(signals(spike,start,end)[0],normal[0])

    def test_tags_count_a_post_once(self):
        self.assertEqual(tags('[" Race ","race",""]'),{'race'})

