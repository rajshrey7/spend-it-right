"""Synthetic release rehearsal. No production input loader, network or locked seeds."""
import json,unittest,tempfile
from pathlib import Path
from datetime import date,timedelta
from unittest.mock import patch
from eval.release import gate,run
from eval.release.projection import ingest
from src.intel import np


class Scout:
    def predict(self,x,num_threads):
        assert x.shape==(80,11)
        return x[:,0]


def fixture():
    start=date(2018,6,1)
    policy=dict(start=str(start),end=str(start+timedelta(days=55)),seed=42,per_stratum=100,lag=7,
                model='synthetic',prompt='Fixture only')
    topics=['word'+str(i) for i in range(80)]
    def predict(mode,x,size=10):
        assert len(x[0])==(23 if mode=='caption' else 16)
        assert all(r[12]==size for r in x)
        return np.tile([-.5,.1 if size==10 else .2,.6],(len(x),1))
    models=dict(infer=predict,topics=topics,scout=Scout(),interval=[-.8,.8],
                scale=dict(cap=.99,edges=[.1,.5],S=[1,1.1,1.2]))
    roster={f'k{i}':'seen' if i<50 else 'unseen' for i in range(56)}
    people={k:(120000,40000) for k in roster}
    histories={}
    for i,ch in enumerate(roster):
        tag=json.dumps(topics[(i%8)*10:(1+i%8)*10])
        histories[ch]=[(start+timedelta(days=j),ch+'_'+str(j),10+i+j%13,'gaming story',tag,str(i%3))
                       for j in range(-140,56,2)]
    return (people,roster,histories,{}),policy,models,start-timedelta(days=141),start-timedelta(days=60),lambda k,t:t


class Pacing(unittest.TestCase):
    def setUp(self):
        from eval.release import pacing
        self.now=0.
        self.events=[]
        self.clock=self.enterContext(patch.object(pacing,'time'))
        self.clock.monotonic.side_effect=lambda:self.now
        self.clock.time.side_effect=lambda:1700000000+self.now
        self.clock.sleep.side_effect=self.advance

    def advance(self,seconds):
        self.now+=seconds

    def error(self,status=429,delay=None):
        from urllib.error import HTTPError
        headers={} if delay is None else {'Retry-After':delay}
        return HTTPError('https://example.invalid',status,'fixture',headers,None)

    def sender(self,send,remaining=2000):
        from eval.release.pacing import paced_sender
        return paced_sender(send,self.clock.time()+remaining,
                            lambda kind,event:self.events.append((kind,event)))

    def test_throttled_pipeline_scores_exactly_200(self):
        calls=[]
        def send(prompt):
            calls.append((self.now,prompt))
            self.advance(.25)
            if len(calls)==2:
                raise self.error(delay='17')
            return dict(modelVersion='synthetic',usageMetadata={},candidates=[dict(
                finishReason='STOP',content=dict(parts=[dict(text='{"views":22}')]))])
        with tempfile.TemporaryDirectory() as tmp:
            result=run.evaluate(run.prepare(*fixture()),Path(tmp),range(20),send,
                                lambda usage:'0.0001',expires_at=self.clock.time()+2000)
            events=[json.loads(s) for s in (Path(tmp)/'private.jsonl').read_text().splitlines()]
        self.assertEqual(len(calls),201)
        self.assertEqual(calls[1][1],calls[2][1])
        self.assertEqual(calls[2][0]-calls[1][0],17.25)
        self.assertTrue(all(b[0]-a[0]>=5 for a,b in zip(calls,calls[1:])))
        self.assertEqual([p for _,p in calls[:2]+calls[3:]],
                         [e['data']['prompt'] for e in events if e['kind']=='request'])
        self.assertEqual(sum(e['kind']=='rate_limit' for e in events),1)
        self.assertEqual(sum(e['kind']=='response' for e in events),200)
        self.assertEqual(events[-1]['data']['calls'],200)
        self.assertEqual(result['paired']['cost_usd'],'0.0200')
        self.assertEqual(result['paired']['status'],'COMPLETE')

    def test_exhaustion_is_bounded(self):
        from urllib.error import HTTPError
        times=[]
        def reject(prompt):
            times.append(self.now)
            raise self.error(delay='invalid')
        with self.assertRaises(HTTPError):
            self.sender(reject)('fixture')
        self.assertEqual(times,[0,10,30,70])

    def test_no_ambiguous_retry_or_wait_past_expiry(self):
        from unittest.mock import Mock
        for error in (TimeoutError(),self.error(503),self.error(403),
                      self.error(delay='121'),self.error(delay='20')):
            send=Mock(side_effect=error)
            with self.assertRaises(type(error)):
                self.sender(send,20)('fixture')
            send.assert_called_once_with('fixture')
        self.assertEqual(self.now,0)
        send=Mock(return_value={})
        request=self.sender(send,5)
        request('first')
        with self.assertRaises(PermissionError):
            request('second')
        send.assert_called_once_with('first')

    def test_http_date_and_slow_response(self):
        from email.utils import formatdate
        from unittest.mock import Mock
        date_header=formatdate(self.clock.time()+32,usegmt=True)
        send=Mock(side_effect=[self.error(delay=date_header),{},{}])
        request=self.sender(send)
        request('first')
        self.assertEqual(self.now,32)
        self.advance(8)
        request('next')
        self.assertEqual(self.now,40)


class Pipeline(unittest.TestCase):
    def test_all_components(self):
        calls=[]
        def send(prompt):
            payload=json.loads(prompt.splitlines()[-1])
            self.assertEqual(set(payload),{'caption','date','history'})
            self.assertEqual(len(payload['history']),10)
            calls.append(prompt)
            return dict(modelVersion='synthetic',usageMetadata={},candidates=[dict(finishReason='STOP',
                content=dict(parts=[dict(text='{"views":22}')]))])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            approval=dict(commit='a'*40)
            receipt=dict(commit=approval['commit'],receipt_id='synthetic')
            def preflight(_):
                self.assertFalse((root/'evaluation.once').exists())
                return run.prepare(*fixture())
            def execute(bundle,vault):
                self.assertTrue((root/'evaluation.once').exists())
                return run.evaluate(bundle,vault,range(20),send,lambda meter:'0.0001')
            with patch.object(gate,'unlock',return_value=(approval,receipt,root)),patch.object(gate,'repo',return_value=('a'*40,'b'*40)),patch.object(gate,'evidence',return_value=(approval,receipt)),patch.object(gate,'authorize'),patch.object(gate,'verify_assets'),patch('builtins.input',return_value='RUN ONCE'):
                result=gate.execute(preflight,execute)
            self.assertEqual(len(calls),200)
            self.assertEqual(len(result['auditor']['draws']),20)
            self.assertEqual(len(result['trend']['dates']),5)
            self.assertEqual(len(result['spending']['plans']),80)
            for r in result['spending']['plans']:
                self.assertLessEqual(r['spent'],r['budget'])
                self.assertEqual(len(r['altered']),11 if r['mode'].startswith('stress') else 0)
            self.assertEqual(result['intel']['seen']['rows'],50*28)
            self.assertEqual(result['intel']['unseen']['rows'],6*28)
            self.assertIn('three',result['intel']['unseen'])
            self.assertNotIn('three',result['intel']['seen'])
            self.assertEqual(result['paired']['status'],'COMPLETE')
            for group in ('seen','unseen'):
                paired=result['paired']['mae'][group]
                self.assertEqual(paired['n'],100)
                self.assertEqual(len(paired['improvement']['gemini']['ci95']),2)
            events=[json.loads(s) for s in (root/'private.jsonl').read_text().splitlines()]
            self.assertEqual(sum(r['kind']=='response' for r in events),200)
            self.assertEqual(events[-1]['data']['sha256'],gate.checksum((root/'results.json').read_bytes()))

    def test_rejected_projection_and_sample(self):
        data,policy,models,*rest=fixture()
        data[1].clear()
        with self.assertRaises(PermissionError):run.prepare(data,policy,models,*rest)
        data,policy,models,*rest=fixture()
        data[1].update(dict.fromkeys(data[1],'seen'))
        with self.assertRaises(PermissionError):run.prepare(data,policy,models,*rest)
        data,policy,models,*rest=fixture()
        for rows in data[2].values():
            rows[:]=[(*r[:4],'[]',r[5]) for r in rows]
        with self.assertRaises(PermissionError):run.prepare(data,policy,models,*rest)

    def test_direct_calls_cannot_open_inputs(self):
        from eval.release import projection
        with self.assertRaises(PermissionError):projection.load({}, {})
        with self.assertRaises(PermissionError):run.preflight({})

    def test_archive_projection(self):
        rows={'example':[]}
        record=dict(channel_id='example',upload_date='2018-01-01',display_id='key',view_count=1057.0,title='Example')
        source=[json.dumps(r) for r in [record,record,dict(record,upload_date='2017-12-31'),dict(record,channel_id='other')]]
        stats=ingest(rows,source,dict(start='2018-01-01',end='2018-02-25'),set())
        self.assertEqual(stats,dict(kept=1,duplicate=1))
        self.assertEqual(rows['example'][0][2],1057)
