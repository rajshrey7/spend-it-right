import unittest
from app.app import handle,versions
from src.planner.plan import concern,Adapter,plan,parse,LIMITS
from unittest.mock import patch

class Campaign(unittest.TestCase):
    def test_boundaries(self):
        for d,f,b,expected in [(.9,.6,0,True),(.89,.45,.06,True),(.8,.46,.07,True),(.89,.46,.069,False)]:
            self.assertEqual(concern(dict(distrust=d,fit=f,avoid=b)),expected)

    @patch.dict('os.environ',{'LIVE_LLM':'0'})
    def test_review_flow(self):
        draft=handle(dict(op='brief',text='Acme gaming headset 6 lakh',date='2019-06-10'))
        p=handle(dict(op='solve',ticket=draft['ticket']))
        self.assertEqual(len(p['ledger']),4)
        self.assertEqual(p['spent'],600000)
        self.assertTrue(all(e['mode']=='cache' for e in p['calls']))
        ch=p['items'][0][0]
        def request(text):return handle(dict(op='edit',text=text,version=p['version']))
        self.assertIn(ch,request('why '+ch)['answer'])
        self.assertIn('answer',request('why not '+next(iter(p['reasons']))))
        self.assertEqual(request('share 40%')['inputs']['rules'],'outside default rules')
        self.assertEqual(request('budget 10 lakh')['inputs']['brief']['budget_inr'],1000000)
        self.assertEqual(request('max posts 2')['inputs']['limits']['max_posts'],2)
        self.assertIn(ch,request('include '+ch)['inputs']['forced'])
        change=request('exclude '+ch)
        self.assertEqual(versions[p['version']]['brief']['excluded_creators'],[])
        q=handle(dict(op='solve',ticket=change['ticket']),offline=True)
        self.assertNotIn(ch,[r[0] for r in q['items']])
        self.assertTrue(handle(dict(op='approve',version=q['version']))['approved'])
        with self.assertRaises(KeyError):handle(dict(op='solve',ticket=change['ticket']))
        with self.assertRaises(ValueError):plan(p['date'],dict(p['brief'],budget_inr=100),Adapter(offline=True))

