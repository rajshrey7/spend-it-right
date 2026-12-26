"""No network. Exercise the Gemini wire format, grounding, and recorder budgets."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from src.llm.adapter import Adapter
from src.llm.language import ruling


def candidate(ch='C0001'):
    return dict(f1=ch,f2='91%',f3='42%',f4='1%',f6=.05,f8=800,f12='title shift')


def reply(ch='C0001'):
    return dict(creator_id=ch,action='cap_1',cited_fact_ids=['f1','f2','f6','f8','f12'],
                reason='Limit {{f1}} given {{f2}} and {{f12}} despite {{f6}} and {{f8}}.')


class ResolverTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        for ctx in (patch.dict(os.environ,dict(LIVE_LLM='1',GEMINI_API_KEY='mock-private-value')),
                    patch('src.llm.adapter.Path',lambda p:self.folder/Path(p).name)):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_wire_schema_and_json_fence(self):
        from src.llm.adapter import gemini
        def generate(prompt,timeout,extra):
            schema=extra['responseSchema']
            self.assertEqual(set(schema['properties']),set(reply()))
            self.assertEqual(set(schema['required']),set(reply()))
            props=schema['properties']
            self.assertEqual(props['creator_id']['enum'],['C0001'])
            self.assertEqual(props['action']['enum'],['keep','cap_1','exclude'])
            self.assertEqual(set(props['cited_fact_ids']['items']['enum']),set(candidate()))
            parts=[dict(text='internal',thought=True),dict(text='\n```json\r\n'),dict(text=json.dumps(reply())+'\r\n```')]
            return dict(candidates=[dict(content=dict(parts=parts))],usageMetadata=dict(promptTokenCount=27,candidatesTokenCount=31))
        with patch('src.llm.adapter.generate_raw',generate):
            a=Adapter(provider=gemini,cache={})
            decision=ruling(a,candidate())
            self.assertFalse(decision.get('fallback'))
            self.assertIn('title shift',decision['rendered'])
            self.assertEqual(a.events[0]['output_tokens'],31)

    def test_rejection_codes(self):
        for patch_fields,code in [
            (dict(reason=reply()['reason']+' 2'),'raw_digit_in_text'),
            (dict(reason=reply()['reason']+' {{f99}}'),'invalid_fact_id'),
            (dict(cited_fact_ids=['f1','f2','f90']),'invalid_fact_id'),
            (dict(action='keep_1'),'invalid_action'),
            (dict(extra='x'),'invalid_fields'),
            (dict(reason='{{f1}} {{f2}}'),'citation_mismatch')]:
            with self.subTest(code=code):
                a=Adapter(provider=lambda *_:(json.dumps(dict(reply(),**patch_fields)),{}),cache={})
                self.assertTrue(ruling(a,candidate())['fallback'])
                self.assertEqual(a.events[0]['error'],'ValueError: '+code)
        for raw in ['{','Prose '+json.dumps(reply()),'[]']:
            self.assertTrue(ruling(Adapter(provider=lambda *_:(raw,{})),candidate())['fallback'])

    def test_record_five_with_delays_and_retry(self):
        from app import record_resolver
        clock=[0.]
        timeouts=[]
        def delayed(prompt,timeout):
            timeouts.append(timeout)
            clock[0]+=1.2
            if len(timeouts)==3:
                clock[0]+=timeout
                raise TimeoutError('mock-private-value')
            ch=json.loads(prompt)['input']['facts']['f1']
            return json.dumps(reply(ch)),{}
        def dispatch(data,**kw):
            if data['op']=='brief':
                self.assertTrue(kw['offline'])
                return dict(ticket='dev')
            a=Adapter(provider=delayed,cache={},**kw)
            ledger=[ruling(a,candidate(f'C{i:04d}')) for i in range(5)]
            self.assertTrue(all(not r.get('fallback') for r in ledger))
            return dict(calls=a.events,ledger=ledger)
        output=io.StringIO()
        with patch('app.record_resolver.handle',dispatch),patch('src.llm.adapter.time.monotonic',lambda:clock[0]),redirect_stdout(output):
            record_resolver.main()
        self.assertEqual(timeouts,[12]*6)
        self.assertIn('Validated provider decisions 5 of 5',output.getvalue())
        self.assertIn('TimeoutError',output.getvalue())
        self.assertNotIn('mock-private-value',output.getvalue()+(self.folder/'stage7_calls.jsonl').read_text())

    def test_exact_citations_and_corrective_replay(self):
        # The repeated signal counts once. Neither creator_id nor action is prose.
        facts=candidate()
        good=reply()
        good['reason']+=' Consider {{f12}}.'
        for cited in (good['cited_fact_ids'][:-1],good['cited_fact_ids']+['f3']):
            bad=json.dumps(dict(good,cited_fact_ids=cited))
            a=Adapter(provider=lambda *_:(bad,{}),cache={})
            self.assertTrue(ruling(a,facts)['fallback'])
            self.assertEqual(a.events[0]['error'],'ValueError: citation_mismatch')

        prompts=[]
        def fake_gemini(prompt,timeout):
            prompts.append(json.loads(prompt))
            return (bad if len(prompts)==1 else json.dumps(good)),{}
        with patch('src.llm.adapter.gemini',fake_gemini):
            a=Adapter(provider=fake_gemini,cache={},recording=True)
            decision=ruling(a,facts)
        self.assertFalse(decision.get('fallback'))
        self.assertEqual([e['error'] for e in a.events],['ValueError: citation_mismatch',None])
        self.assertNotEqual(a.events[0]['key'],a.events[1]['key'])
        self.assertEqual(len(prompts),2)
        hint=prompts[1]['input'].pop('repair')
        self.assertIn('citation_mismatch',hint)
        self.assertIn('cited_fact_ids',hint)
        self.assertIn('{{fN}}',hint)
        self.assertEqual(prompts[0],prompts[1])
        self.assertIn('Only reason counts',prompts[0]['instruction'])
        with patch.dict(os.environ,{'LIVE_LLM':'0'}),patch('src.llm.semantic.Path',lambda path:self.folder/Path(path).name):
            replay=Adapter(cache={})
            self.assertEqual(ruling(replay,facts)['rendered'],decision['rendered'])
            self.assertEqual(replay.events[-1]['mode'],'cache')

    def test_interactive_shared_budget(self):
        clock=[0.]
        attempts=[]
        def slow(prompt,timeout):
            attempts.append(timeout)
            clock[0]+=timeout
            raise TimeoutError()
        with patch('src.llm.adapter.time.monotonic',lambda:clock[0]):
            a=Adapter(provider=slow,cache={})
            for _ in range(5):
                self.assertTrue(ruling(a,candidate())['fallback'])
            self.assertEqual(attempts,[2,2])
