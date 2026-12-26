import unittest,io,json,os
from contextlib import redirect_stdout
from unittest.mock import patch
from src.llm.smoke_live import smoke

class LiveBriefTest(unittest.TestCase):
    def test_key_and_single_attempt(self):
        payload=dict(brand='Acme',goal='views',topics=['gaming'],avoid=[],budget_inr=600000,excluded_creators=[],unsupported=[])
        calls=[]
        def send(prompt,timeout):
            calls.append(prompt)
            return json.dumps(payload),dict(promptTokenCount=8,candidatesTokenCount=5,thoughtsTokenCount=2)
        buf=io.StringIO()
        with patch.dict(os.environ,dict(LIVE_LLM='1',GEMINI_API_KEY='never-display-this')),redirect_stdout(buf):
            self.assertEqual(smoke(send),0)
        self.assertEqual(len(calls),1)
        self.assertNotIn('never-display-this',calls[0]+buf.getvalue())
        self.assertEqual(json.loads(buf.getvalue())['http_status'],200)
    def test_disabled(self):
        with patch.dict(os.environ,dict(LIVE_LLM='0')):
            self.assertEqual(smoke(lambda *_:self.fail('network')),2)
