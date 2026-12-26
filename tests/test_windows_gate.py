"""Native filesystem, fake Git IDs and no private inputs."""
import tempfile,unittest,os,json
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from eval.release import gate


class NativeGate(unittest.TestCase):
    def test_operator_evidence_requires_approval(self):
        from eval.release import receipt
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            archive=root/'fictional.gz'
            archive.write_bytes(b'synthetic input')
            head,tag='a'*40,'b'*40
            answers=[head,'fixture','organizer','2017-01-01T00:00:00Z',
                     '2017-01-02T00:00:00Z','2099-01-03T00:00:00Z',str(archive)]
            with patch.object(gate,'ROOT',root), patch.object(gate,'repo',return_value=(head,tag)), patch('sys.stdin.isatty',return_value=True):
                with patch('builtins.input',side_effect=answers+['no']):
                    with self.assertRaises(PermissionError):receipt.main()
                self.assertFalse((root/'receipt.json').exists())
                with patch('builtins.input',side_effect=answers+['APPROVE']):receipt.main()
                cert,proof=gate.evidence(root)
                gate.authorize(cert,head,tag,proof,datetime.now(timezone.utc))
                self.assertEqual(cert['archive_sha256'],gate.checksum(archive.read_bytes()))
                self.assertFalse((root/'journal').exists())
                with self.assertRaises(PermissionError):receipt.main()

    def test_native_receipt_and_second_attempt(self):
        head='a'*40
        tag='b'*40
        now=datetime.now(timezone.utc)
        def stamp(days):return (now+timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')
        receipt=dict(commit=head,submitted=True,receipt_id='test',organizer='synthetic',
                     submitted_utc=stamp(-3),freeze_utc=stamp(-2))
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            raw=json.dumps(receipt).encode()
            (root/'receipt.json').write_bytes(raw)
            cert=dict(commit=head,tag_object=tag,receipt_sha256=gate.checksum(raw),authorized=True,
                      organizer_freeze=stamp(-2),approved_utc=stamp(-1),expires_utc=stamp(1),
                      sharing_approved=True,operator_approved=True,provider_approved=True,
                      policy_approved=True,authorized_requests=200)
            (root/'approval.json').write_text(json.dumps(cert))
            with patch.object(gate,'ROOT',root),patch.object(gate,'repo',return_value=(head,tag)),patch.object(gate,'verify_assets'),patch('sys.stdin.isatty',return_value=True),patch.dict(os.environ,dict(LIVE_LLM='1',GEMINI_API_KEY='mock-only'),clear=True),patch('builtins.input',side_effect=[head,head,'RUN ONCE']):
                with patch.dict(os.environ,GIT_CONFIG_COUNT='1'):
                    with self.assertRaisesRegex(PermissionError,'Custom Git'):gate.unlock()
                def bad(_):raise ValueError('projection')
                with self.assertRaises(ValueError):gate.execute(bad,None)
                self.assertFalse((root/'journal/day12.once').exists())
                self.assertEqual(gate.execute(lambda a:7,lambda n,vault:n),7)
                with self.assertRaises(PermissionError):gate.unlock()

    def test_preflight_and_consent_precede_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            vault=Path(folder)
            approval={'commit':'a'*40}
            receipt={'receipt_id':'fixture','commit':'a'*40}
            def fail(*args):raise ValueError('projection')
            with patch.object(gate,'unlock',return_value=(approval,receipt,vault)), patch.object(gate,'repo',return_value=('a'*40,'b'*40)), patch.object(gate,'evidence',return_value=(approval,receipt)), patch.object(gate,'authorize'),patch.object(gate,'verify_assets') as verify:
                with self.assertRaises(ValueError):gate.execute(fail,fail)
                with patch('builtins.input',side_effect=AssertionError('Unexpected claim prompt')):
                    gate.execute(lambda _:1,fail,check_only=True)
                self.assertEqual(list(vault.iterdir()),[])
                with patch('builtins.input',return_value='no'):
                    with self.assertRaises(PermissionError):gate.execute(lambda _:1,fail)
                with patch('builtins.input',return_value='RUN ONCE'):
                    verify.side_effect=ValueError('hash')
                    with self.assertRaises(ValueError):gate.execute(lambda _:1,fail)
                    self.assertEqual(list(vault.iterdir()),[])
                    verify.side_effect=None
                    with self.assertRaises(ValueError):gate.execute(lambda _:1,fail)
                    self.assertTrue((vault/'day12.once').exists())
                    with self.assertRaises(PermissionError):gate.execute(lambda _:1,fail)
