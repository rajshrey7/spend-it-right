import pytest
from app import app
from src.llm.language import edit
from src.llm.adapter import Adapter
from app.resilience import fast_order


def test_local_phrases():
    adapter=Adapter(offline=True)
    assert edit('6 lakh karo',adapter)['value']==600000
    assert edit('max 2 posts',adapter)['value']=='max_posts=2'
    assert edit('C1288 hatao',adapter)==dict(intent='exclude',value='C1288')
    assert not adapter.events


def test_stress_solver_matches_reference():
    group={str(i):dict(person=(1000000 if i%3==0 else 3,10000*(1+i%3)),
                       scores=[100+i,170+i,215+i]) for i in range(14)}
    for b in (160000,190000,220000):
        for forced in ([],['2']):
            for cap in [22,35]:
                rules=dict(app.LIMITS,share=cap)
                order=fast_order(group,b,rules,forced)
                def score(order):
                    return sum(group[k]['scores'][n-1] for k,n in order.items())
                assert score(order)==score(app.solve(group,b,rules,forced))


def test_reviewed_resilience_and_replay(monkeypatch):
    monkeypatch.setenv('LIVE_LLM','0')
    ticket=app.handle(dict(op='brief',text='Acme gaming headset 6 lakh',date='2019-06-10'),offline=True)
    p=app.handle(dict(op='solve',ticket=ticket['ticket']),offline=True)
    r=p['resilience']
    assert len(r['curve'])==9 and len(r['plans'])==4
    assert r['plans']['Recommended']['expected']==pytest.approx(p['expected'])
    assert p['latency_ms']>0 and float(p['api_cost_usd'])==0
    assert set(r['badges'])=={row[0] for row in p['items']}
    assert all(0<=v<=8 for v in r['retained'].values())
    assert set(r['ablation'])=={'Intel','Auditor','Delivery','Trend','Resolver'}
    assert r['marginal']['cpm']==pytest.approx(1000*r['marginal']['extra_spend']/r['marginal']['views'])
    version=p['version']
    guarded=app.handle(dict(op='resilience',version=version,guard=True),offline=True)
    assert guarded['feasible'] and guarded['plans']['Recommended']['top']<=132000
    with pytest.raises(ValueError):
        app.handle(dict(op='replay28',version=version),offline=True)
    app.handle(dict(op='approve',version=version),offline=True)
    assert app.handle(dict(op='replay28',version=version),offline=True)['days']==28

def test_checksum_and_packed_inference():
    from src.planner.portable import validate
    from pathlib import Path
    import hashlib
    meta=validate()
    assert len(meta['source_commit'])==40
    expert=Path('snapshot/research20/intel_v2/selected')
    import json
    digest=hashlib.sha256()
    for part in sorted(expert.glob('transfer.npz.*')):
        with part.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024*1024),b''):
                digest.update(chunk)
    assert digest.hexdigest()==json.loads((expert/'manifest.json').read_bytes())['files']['transfer.npz']
    assert all(not path.startswith('work/') for path in meta['sha256'])


def test_forced_creator_guard():
    candidates={str(i):dict(person=(5000,40000 if i==0 else 10000),scores=[100]) for i in range(10)}
    assert fast_order(candidates,160000,dict(app.LIMITS,share=22),['0']) is None
    assert fast_order(candidates,160000,app.LIMITS,['0'])['0']==1
