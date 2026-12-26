import os
import unittest
from unittest.mock import patch
from app.app import same_origin
from src.llm.adapter import Adapter
from src.llm.language import parse


class CloudTests(unittest.TestCase):
    def test_origin(self):
        for host in ('127.0.0.1:8077','demo.onrender.com','review.hf.space'):
            self.assertTrue(same_origin(host,'https://'+host))
            self.assertFalse(same_origin(host,'https://'+host+'.example'))
            self.assertFalse(same_origin(host,'null'))

    def test_no_key_replays_cache(self):
        with patch.dict(os.environ,{'LIVE_LLM':'1','GEMINI_API_KEY':''}):
            adapter=Adapter(provider=lambda *_:self.fail('Unexpected paid call'))
            self.assertEqual(parse('Acme gaming headset 6 lakh',adapter)['budget_inr'],600000)
            self.assertEqual(adapter.events[0]['mode'],'cache')
