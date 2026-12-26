"""Explicit fixture authoring, then independent cache and offline replay."""
from src.planner.plan import *
from src.llm.adapter import cache_path,request_key
from src.planner.snapshot import development
from src.intel import tmp
import csv,statistics,os,sys

folder=Path('reports/stage8/cache_replay')
folder.mkdir(exist_ok=True,parents=True)
def dump(name,content):
    (folder/name).write_text(json.dumps(dict(note=NOTE,results=content),indent=2),encoding='utf8')

def examples():
    fixtures={}
    def add(task,data,prompt,obj):
        key,_=request_key(task,data,prompt)
        fixtures[key]=dict(response=json.dumps(obj),origin='authored offline example',usage={})
    a=Adapter(offline=True)
    for ds in pools:
        for budget in (600000,1000000):
            s='Acme gaming headset '+('6 lakh' if budget==600000 else '10 lakh')
            brief=parse(s,a)
            add('brief',dict(text=s),BRIEF,brief)
            p=plan(ds,brief,a)
            for row in p['ledger']:
                f=row['facts']
                action='cap_1' if float(f['f2'][:-1])>=90 or float(f['f4'][:-1])>=7 else 'keep'
                add('resolver',f,RULE,dict(creator_id=f['f1'],action=action,cited_fact_ids=['f1','f2','f3','f4'],reason='Review {{f1}} for distrust {{f2}}, relevance {{f3}} and avoidance {{f4}}.'))
            for j in range(0,len(p['facts']),7):
                facts={k:p['facts'][k] for k in list(p['facts'])[j:j+7]}
                add('why',facts,WHY,dict(text='Creator %s has %s posts costing %s with %s expected views, relevance %s, lower estimate %s and upper estimate %s.'%tuple('{{'+k+'}}' for k in facts)))
    for s in ('budget 6 lakh','budget 10 lakh','why'):
        change=edit(s,a)
        change['value']=str(change['value'])
        add('edit',dict(text=s),EDIT,change)
    cache_path.write_text(json.dumps(fixtures,indent=2,sort_keys=True))
    print('fixtures',len(fixtures),flush=True)

def replay():
    dev,_=development()
    ids={f'C{i:04d}':ch for i,ch in enumerate(sorted(dev),1)}
    from src.planner.planner import risk_plan
    from eval.ablate import eligible
    independent={}
    rows=[]; ledgers=[]
    for ds in pools:
        for b in (600000,1000000):
            a=Adapter()
            brief=parse('Acme gaming headset '+('6 lakh' if b==600000 else '10 lakh'),a)
            off=plan(ds,brief,a,enabled=False)
            # Cross-check against the unpruned planner with the same frozen scores.
            group={k:r for k,r in pools[ds].items() if eligible(r) and 100*r['person'][1]<=35*b}
            independent[ds,b]=risk_plan({k:r['person'] for k,r in group.items()},
                                        {k:r['scores'] for k,r in group.items()},b)
            on=plan(ds,brief,a)
            assert all(e['mode']=='cache' for e in a.events)
            ledgers.append(dict(date=ds,budget=b,ledger=on['ledger'],changes=on['changes'],unspent_change=on['unspent_change']))
            rows.append(dict(date=ds,budget=b,eligible=on['eligible'],rulings=len(on['ledger']),moved=on['moved_inr'],off=off['items'],on=on['items'],spent=on['spent']))
    # Load replay outcomes after all allocations are locked.
    labels=json.loads((tmp/'labels.json').read_text())
    for r in rows:
        for k in ('off','on'):
            r[k]=sum(sum(labels[r['date']][ids[row[0]]][:row[1]]) for row in r[k])
        r['delta']=r['on']-r['off']
        print(r,flush=True)
        order=independent[r['date'],r['budget']]
        assert r['off']==sum(sum(labels[r['date']][ids[ch]][:n]) for ch,n in order.items())
    dump('ledger.json',ledgers)
    dump('replay.json',rows)

if __name__=='__main__':
    assert os.getenv('LIVE_LLM')!='1'
    if '--fixtures' in sys.argv:examples()
    replay()
