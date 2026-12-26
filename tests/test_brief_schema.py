import io,json,os,unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from src.llm.smoke_live import smoke
from src.llm.adapter import gemini,decode


class BriefSchemaTests(unittest.TestCase):
    def run_brief(self,body):
        stream=io.StringIO()
        def send(prompt,timeout):
            return body,dict(promptTokenCount=106,candidatesTokenCount=98)
        with patch.dict(os.environ,LIVE_LLM='1',GEMINI_API_KEY='private-test-string'),redirect_stdout(stream):
            status=smoke(send)
        self.assertNotIn('private-test-string',stream.getvalue())
        return status,json.loads(stream.getvalue())

    def test_defaults(self):
        base=dict(budget_inr=600000,topics=['gaming'])
        for updates in [{},*({'goal':v} for v in ('',None,'reach','views','awareness'))]:
            body=json.dumps({**base,**updates})
            for raw in [body,'```json\n'+body+'\n```']:
                status,result=self.run_brief(raw)
                self.assertEqual(status,0)
                self.assertTrue(result['validated'])
        for raw,category,field in [('prefix '+body,'json','body'),
                                   (json.dumps(dict(base,budget_inr='private-test-string')),'schema','budget_inr'),
                                   (json.dumps(dict(base,topics=[])),'schema','topics')]:
            status,result=self.run_brief(raw)
            self.assertEqual((status,result['failure'],result['field']),(1,category,field))

    def test_provider_schema(self):
        with patch('src.llm.adapter.generate_raw',return_value={}) as raw:
            gemini('{"task":"brief"}',2)
            self.assertEqual(raw.call_args.args[2]['responseSchema']['properties']['budget_inr']['type'],'INTEGER')

