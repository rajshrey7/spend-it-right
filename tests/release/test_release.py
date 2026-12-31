"""Release rehearsal only. All dates precede even the tuning period. Zero external I/O."""
import unittest,tempfile,json,os,re,hashlib,math
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timedelta,timezone,date
from eval.release import gate
from eval.release.paired import choose,comparison,check_row,benchmark,extract,prompt_for

CLOCK=datetime(2018,1,3,tzinfo=timezone.utc)
def signed_fields():
    receipt=dict(commit='a'*40,submitted=True,receipt_id='sim',organizer='fixture',
                 cutoff_utc='2018-01-02T00:00:00Z',submitted_utc='2018-01-01T00:00:00Z')
    doc=dict(commit=receipt['commit'],tag_object='b'*40,authorized=True,operator_approved=True,sharing_approved=True,
             organizer_cutoff=receipt['cutoff_utc'],approved_utc='2018-01-02T01:00:00Z',expires_utc='2018-01-04T01:00:00Z',
             policy_approved=True,provider_approved=True,authorized_requests=200)
    return doc,receipt

class LockTest(unittest.TestCase):
    def test_prior_claim_name_still_blocks_an_attempt(self):
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            old = vault / 'previous.once'
            old.write_bytes(b'claimed')
            with self.assertRaises(FileExistsError):
                gate.claim(vault, signed_fields()[1])
            self.assertEqual(list(vault.iterdir()), [old])
            self.assertEqual(old.read_bytes(), b'claimed')

    def test_default_before_access(self):
        with patch.dict(os.environ,{'FINAL':'0'}),patch.object(gate,'git',side_effect=AssertionError),patch.object(gate,'evidence',side_effect=AssertionError):
            with self.assertRaises(PermissionError):gate.unlock()
    def test_repo(self):
        with patch.dict(os.environ,{'FINAL':'1'}),patch.object(gate,'git') as command:
            for dirty,typ,target in [('M file','tag','a'),('','commit','a'),('','tag','c')]:
                command.side_effect=[str(Path.cwd()),dirty,'a',typ,target]
                with self.assertRaises(PermissionError):gate.repo()
            command.side_effect=[str(Path.cwd()),'','a','tag','a','H source','b']
            self.assertEqual(gate.repo(),('a','b'))
    def test_approval_and_clock(self):
        doc,receipt=signed_fields()
        def check(obj,clock=CLOCK):
            gate.authorize(obj,'a'*40,'b'*40,receipt,clock)
        check(doc)
        for k,v in [('commit','c'*40),('tag_object','f'*40),('authorized',False),('sharing_approved',False),('authorized_requests',201),('provider_approved',False)]:
            with self.assertRaises(PermissionError):check(dict(doc,**{k:v}))
        for days in [-2,3]:
            with self.assertRaises(PermissionError):check(doc,CLOCK+timedelta(days=days))
    def test_exclusive_failure_marker(self):
        _,receipt=signed_fields()
        with tempfile.TemporaryDirectory() as t:
            path=gate.claim(Path(t),receipt)
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):gate.claim(Path(t),receipt)
            self.assertEqual(path.read_bytes(),before)
    def test_signature_or_hash_failure(self):
        with patch.object(Path,'read_bytes',side_effect=[b'{}',b'{"receipt_sha256":"wrong"}']):
            with self.assertRaises(PermissionError):gate.evidence(Path('.'))
        self.assertNotEqual(gate.checksum(b'fixture'),gate.checksum(b'fixture!'))

class SyntheticOnly(unittest.TestCase):
    def test_locked_caption_features_with_fake_boosters(self):
        from eval.release.run import caption_model
        from src.intel.features import caption_names
        model=unittest.mock.Mock()
        model.feature_name.return_value=caption_names
        with patch('eval.release.run.checksum',return_value='fake'),patch('pathlib.Path.read_bytes',return_value=b'fixture'),patch('src.intel.fit.lgb.Booster',return_value=model),patch('src.intel.fit.predict',side_effect=[[.8],[-.7],[.2]]):
            normal=json.loads
            def fake(data,*a,**kw):
                obj=normal(data,*a,**kw)
                if 'hashes' in obj.get('results',{}):
                    obj['results']['hashes']=dict.fromkeys(obj['results']['hashes'],'fake')
                return obj
            with patch('eval.release.run.json.loads',side_effect=fake):
                engine=caption_model()
            lo,med,hi=engine(self.rows[0],self.past)
            self.assertAlmostEqual(med,.2)
            self.assertLessEqual(lo,-.7)
            self.assertGreaterEqual(hi,.8)

    def setUp(self):
        self.policy=dict(start='2018-02-01',end='2018-02-28',seed=42,per_stratum=100,lag=7,model='fixture',prompt='Synthetic estimate')
        self.roster={'creator_A':'seen','creator_B':'unseen'}
        self.past=[dict(date=str(date(2018,1,j)),key='opaque'+str(j),title='Simple test',visible_views=j) for j in range(1,11)]
        self.rows=[dict(post=hashlib.sha256(str(i).encode()).hexdigest(),creator=list(self.roster)[i%2],date='2018-02-01',caption='Test post',earlier=self.past,activity=[0,7,10]) for i in range(206)]
    def test_eligibility(self):
        for change in (dict(creator='other'),dict(date='2018-03-01'),dict(views=1),dict(caption='https://invalid.example'),dict(activity=[4,4,4]),dict(earlier=self.past[:-1]+[dict(self.past[-1],date='2018-01-31')])):
            with self.assertRaises(PermissionError):check_row(dict(self.rows[0],**change),self.roster,self.policy)
        with self.assertRaises(PermissionError):choose(self.rows[:12],self.roster,self.policy)
        with self.assertRaises(PermissionError):choose(self.rows+[dict(self.rows[0],caption='Changed')],self.roster,self.policy)
    def test_synthetic_pairing(self):
        selected,stats=choose(self.rows+[self.rows[0]],self.roster,self.policy)
        self.assertEqual(stats['duplicates'],1)
        self.assertEqual(selected,choose(reversed(self.rows),self.roster,self.policy)[0])
        self.assertEqual(sum(self.roster[r['creator']]=='seen' for r,_ in selected),100)
        prompts=[];audit=[]
        def stub(prompt):
            prompts.append(prompt)
            self.assertNotIn('creator',prompt)
            self.assertEqual(json.loads(prompt.splitlines()[-1])['history'],list(range(10,0,-1)))
            return dict(modelVersion='fixture',candidates=[dict(finishReason='STOP',content=dict(parts=[dict(text='{}' if len(prompts)==1 else '{"views":8}')]))])
        cases=benchmark(selected,self.roster,self.policy,lambda r,h:(-1.,0.,1.),stub,lambda u:'0',lambda k,r:audit.append(k))
        self.assertEqual(len(prompts),200)
        self.assertEqual(audit.count('response'),200)
        self.assertEqual(audit[0],'locked')
        self.assertEqual(cases[0]['gemini'],0)
        self.assertAlmostEqual(cases[1]['gemini'],math.log(9/6.5))
        results=comparison(cases,{r['post']:8 for r in cases})
        self.assertEqual(results['invalid'],1)
        self.assertEqual(results['mae']['all']['n'],200)
        self.assertEqual(comparison(cases,{})['status'],'INCOMPLETE')
    def test_reject_disabled_transport(self):
        selected,_=choose(self.rows,self.roster,self.policy)
        log=[]
        with self.assertRaises(PermissionError):
            benchmark(selected,self.roster,self.policy,lambda *_:[0.,0.,0.],lambda prompt:dict(modelVersion='changed'),lambda u:'0',lambda k,v:log.append(k))
        self.assertEqual(log,['locked','request','response'])

    def test_no_retries(self):
        def failure(prompt):raise TimeoutError
        selected,_=choose(self.rows,self.roster,self.policy)
        logs=[]
        with self.assertRaises(RuntimeError):benchmark(selected,self.roster,self.policy,lambda *_:[0.,0.,0.],failure,None,lambda k,v:logs.append(k))
        self.assertEqual(logs,['locked','request','abort'])
