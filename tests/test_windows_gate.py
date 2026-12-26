"""Native filesystem, fake Git IDs and no private inputs."""
import tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from eval.release import gate


class NativeGate(unittest.TestCase):
    def test_preflight_and_consent_precede_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            vault=Path(folder)
            approval={'commit':'a'*40}
            receipt={'receipt_id':'fixture','commit':'a'*40}
            def fail(*args):raise ValueError('projection')
            with patch.object(gate,'unlock',return_value=(approval,receipt,vault)), patch.object(gate,'repo',return_value=('a'*40,'b'*40)), patch.object(gate,'evidence',return_value=(approval,receipt)), patch.object(gate,'authorize'),patch.object(gate,'verify_assets') as verify:
                with self.assertRaises(ValueError):gate.execute(fail,fail)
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

