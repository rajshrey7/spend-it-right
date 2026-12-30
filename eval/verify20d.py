"""Compare the active development scorer with the reviewed treatment."""
import json
from datetime import date
from itertools import groupby
from eval.control20d import inputs, OUT, BASE, sample, np
from eval.intel20d import priors
from eval.context20 import day, stream, development
from src.intel.active import Caption


def run():
    rows,(_,ev,_,check,proxy),_ = sample()
    x,_,control = inputs(rows)
    x = np.column_stack([x[ev],np.load(OUT/'primary.npy')[ev],priors(rows)[ev]])
    base = np.column_stack([np.load(BASE/'base.npy',mmap_mode='r')[ev],control[ev,23:]])
    caption = Caption()
    q = caption.predict(base,x)
    target = rows[ev,3]
    for name,mask in [('seen',~proxy),('proxy',proxy)]:
        ix = check & mask
        scores = [abs(q[mask,1]-target[mask]).mean(),abs(q[ix,1]-target[ix]).mean(),
                  ((target>=q[:,0])&(target<=q[:,2]))[ix].mean(),(q[ix,2]-q[ix,0]).mean()]
        expected = json.loads((OUT/'ablation.json').read_bytes())[name]['transfer_scale']
        np.testing.assert_allclose(scores,[expected[k] for k in ('mae','july_mae','coverage','width')],atol=1e-10)
        print(name,scores,flush=True)

    # Also check inference from actual chronological histories on both cohorts.
    ids,_ = development()
    owners = rows[ev,0].astype(int)
    chosen = set(np.unique(owners[proxy])[:3]) | set(np.unique(owners[~proxy])[:3])
    histories,items,indices = {},[],[]
    for i,(ch,g) in enumerate(groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0])):
        if i not in chosen:
            continue
        records = sorted((date.fromisoformat(d),key,v,t,tag) for _,d,key,v,t,tag in g if d<='2019-07-07')
        histories[ch] = records
        days = np.array([day(str(r[0])) for r in records])
        which = np.flatnonzero((days>=day('2019-06-10')) & (days.searchsorted(days-7,'right')>=10))
        idx = np.flatnonzero(owners==i)
        np.testing.assert_array_equal(days[which],rows[ev,1][idx])
        items.extend((dict(creator=ch,index=j),None) for j in which)
        indices.extend(idx)
        if len(histories)==len(chosen):
            break
    actual = caption.score(items,histories,base[indices])
    np.testing.assert_allclose(actual,q[indices],atol=1e-7)
    print('Direct inference parity',len(items))


if __name__=='__main__':
    run()
