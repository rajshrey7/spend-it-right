import unittest
from unittest.mock import patch
from app.app import handle
from app.scenarios import metrics
from src.llm.language import ruling
from src.llm.adapter import Adapter
import tempfile
from pathlib import Path
import os,json


class Scenarios(unittest.TestCase):
    def test_compound(self):
        a=handle(dict(op='brief',date='2019-06-10',text='Acme gaming headset 10 lakh'),offline=True)
        p=handle(dict(op='solve',ticket=a['ticket']),offline=True)
        change=handle(dict(op='edit',text='reduce budget to 6 lakh, exclude the riskiest creator, and limit everyone to 2 posts',version=p['version']),offline=True)
        self.assertEqual(len(change['preview']['value']),3)
        q=handle(dict(op='solve',ticket=change['ticket']),offline=True)
        self.assertLessEqual(q['spent'],600000)
        self.assertEqual(q['limits']['max_posts'],2)
        self.assertEqual(q['trail'][0]['hash'],p['plan_hash'])
        self.assertEqual(q['trail'][1]['hash'],q['plan_hash'])
        self.assertNotIn(change['preview']['value'][1]['value'],dict((v[0],v[1]) for v in q['items']))
        self.assertTrue(all(v[1]<=2 for v in q['items']))
        self.assertEqual(handle(dict(op='approve',version=p['version']))['spent'],p['spent'])
        self.assertEqual(p['brief']['budget_inr'],1000000)
        undo=handle(dict(op='restore',version=q['version'],index=0),offline=True)
        restored=handle(dict(op='solve',ticket=undo['ticket']),offline=True)
        self.assertEqual(restored['items'],p['items'])
        self.assertEqual(restored['spent'],p['spent'])
        self.assertEqual(len(restored['trail']),1)
        for rec in q['ledger']:
            self.assertEqual(rec['without'].get(rec['creator_id'],0),rec['after']) if rec['action']=='keep' else self.assertIn('counter_delta',rec)

    def test_cpm(self):
        p=dict(spent=600000,expected=2400000,exposure=.5,concentration=.2)
        self.assertEqual(metrics(p)['cpm'],250)
        self.assertIsNone(metrics(dict(p,expected=0))['cpm'])

    @patch.dict(os.environ,{'LIVE_LLM':'1','GEMINI_API_KEY':'fixture'})
    def test_semantics(self):
        facts=dict(f1='C0001',f2='92%',f3='40%',f4='0%',f12='title shift',f6=.1,f8=24)
        def check(prompt,timeout):
            payload=json.loads(prompt)['input']
            self.assertEqual(payload['agents']['audit_strongest_relative_signal'],'f12')
            self.assertEqual(payload['facts'],facts)
            return json.dumps(dict(creator_id='C0001',action='keep',cited_fact_ids=['f1','f2','f12','f6','f8'],reason=message)),{}
        with tempfile.TemporaryDirectory() as td,patch('src.llm.adapter.Path',lambda path:Path(td)/Path(path).name),patch('src.llm.adapter.gemini',check):
            for message in ('{{f1}} {{f2}} {{f12}} 50','{{f1}} {{f2}} {{f99}}','invalid'):
                self.assertTrue(ruling(Adapter(provider=check),facts)['fallback'])
            message='Review {{f1}} given {{f2}} and {{f12}} with {{f6}} {{f8}}'
            self.assertEqual(ruling(Adapter(provider=check),facts)['action'],'keep')
            self.assertTrue((Path(td)/'gemini_resolver.jsonl').exists())
            with patch.dict(os.environ,{'LIVE_LLM':'0'}),patch('src.llm.semantic.Path',lambda path:Path(td)/Path(path).name):
                replay=Adapter(cache={})
                self.assertEqual(ruling(replay,facts)['action'],'keep')
                self.assertEqual(replay.events[-1]['mode'],'cache')
                self.assertEqual(replay.events[-1]['incremental_usd'],'0')
            message='Review {{f1}} with {{f2}} {{f12}} {{f6}} {{f8}}'
            with patch('src.llm.adapter.gemini',check):
                self.assertEqual(ruling(Adapter(provider=check),facts)['action'],'keep')
