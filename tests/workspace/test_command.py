from app import app
from app.resilience import evidence, labels
import pytest


def test_command_history_and_publication_offsets():
    for ds,rows in evidence().items():
        assert rows.keys()==labels()[ds].keys()
        for k,(prior,days) in rows.items():
            assert len(prior)<=12 and all(d < -7 for d,v in prior)
            assert days==sorted(days) and all(1<=d<=28 for d in days)
            assert not any(labels()[ds][k][len(days):])


def test_guard_and_receipt():
    def call(op,**args):
        return app.handle(dict(op=op,**args),offline=True)
    t=call('brief',date='2019-06-17',text='Acme gaming headset 10 lakh')
    p=call('solve',ticket=t['ticket'])
    assert p['range']['p10']<=p['range']['p50']<=p['range']['p90']
    with pytest.raises(ValueError):
        call('guard',version=p['version'],enabled='false')
    t=call('guard',version=p['version'],enabled=True)
    g=call('solve',ticket=t['ticket'])
    assert g['limits']['share']==22 and g['resilience']['top1_after']<=.22
    assert p['limits']['share']==35
    with pytest.raises(ValueError):
        call('replay28',version=g['version'])
    call('approve',version=g['version'])
    replay=call('replay28',version=g['version'])
    assert len(replay['series'])==3
    assert sum(e['views'] for e in replay['series']['Recommended'])==replay['views']
