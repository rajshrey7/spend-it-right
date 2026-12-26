import unittest,os,json
from unittest.mock import patch
from src.llm.language import *
from src.llm.adapter import Adapter,charge,request_key

class Grounding(unittest.TestCase):
    def test_render(self):
        self.assertEqual(ground('first one {{f1}}',{'f1':'₹60'}),'first one ₹60')
        for s in ('7','₹','$','%','{{f9}}','C0012','{f1}','€','{{f1}}}'):
            with self.assertRaises(ValueError):ground('{{f1}} '+s,{'f1':'C0012'})
    def test_parser(self):
        a=Adapter(offline=True)
        for value in ('6 lakh','₹6,00,000','600k'):
            parsed=parse('Acme gaming headset '+value+' women in Delhi age 18-24 conversions',a)
            self.assertEqual(parsed['budget_inr'],600000)
            self.assertEqual(len(parsed['unsupported']),4)
        for s,k in [('exclude C0001','exclude'),('include C0001','include'),('budget 6 lakh','set_budget'),('change topics to gaming','change_topics'),('max posts 2','change_limit'),('why','why'),('why not C0001','why_not')]:
            self.assertEqual(edit(s,a)['intent'],k)
    def test_retry(self):
        with patch.dict(os.environ,dict(LIVE_LLM='1',GEMINI_API_KEY='test')):
            a=Adapter(provider=lambda p,t:('{"text":"₹5"}',{}))
            self.assertEqual(explain(a,{'f1':'ok'},'{{f1}}'),'ok')
            self.assertEqual(len([e for e in a.events if e['mode']=='live']),2)
    def test_ruling(self):
        facts={'f1':'C0001','f2':'90%','f3':'40%','f4':'10%'}
        for raw in ['{',json.dumps(dict(creator_id='C0001',action='keep',cited_fact_ids=['f1','f8'],reason='{{f1}} {{f8}}'))]:
            key,_=request_key('resolver',facts,RULE)
            with patch.dict(os.environ,dict(LIVE_LLM='0')):
                self.assertEqual(ruling(Adapter(cache={key:dict(response=raw)}),facts)['action'],'cap_1')
    def test_usage(self):
        self.assertAlmostEqual(float(charge(dict(promptTokenCount=100,candidatesTokenCount=10,thoughtsTokenCount=1))),.0000415)
        self.assertIsNone(charge({}))
