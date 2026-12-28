import unittest
from unittest.mock import patch
from app.app import handle,update_cost
from src.planner.integrity import load_snapshot


class Receipt(unittest.TestCase):
    def test_estimates_and_cost(self):
        draft=handle(dict(op='brief',text='Acme gaming headset 6 lakh',date='2019-06-10'),offline=True)
        plan=handle(dict(op='solve',ticket=draft['ticket']),offline=True)
        receipt=handle(dict(op='approve',version=plan['version']),offline=True)
        self.assertEqual(receipt['llm_cost_usd'],'0')
        self.assertIn('92/115',receipt['range']['label'])
        self.assertIn('5/10',receipt['range']['label'])
        self.assertIn('69/104',receipt['range']['label'])
        for j,(ch,n,c,v,f,l,u) in enumerate(receipt['items']):
            self.assertGreaterEqual(u,l)
            self.assertEqual(receipt['facts']['f'+str(7*(j+1))],u)
            self.assertEqual(receipt['creator_estimates'][ch],dict(lower_views=l,upper_views=u,expected_views=v))
        p={'calls':[]}
        update_cost(p,[{'incremental_usd':'0.01'},{'incremental_usd':'0.025'}])
        self.assertEqual(p['llm_cost_usd'],'0.035')
        update_cost(p,[{'incremental_usd':None}])
        self.assertIsNone(p['llm_cost_usd'])

    def test_hash_mismatch(self):
        with patch('src.planner.integrity.fingerprint',return_value='changed'):
            with self.assertRaises(ValueError):load_snapshot('stage7_pool.json')
