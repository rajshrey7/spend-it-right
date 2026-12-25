from stage6.data import *
from collections import defaultdict
import hashlib

def run():
    weekly=defaultdict(Counter)
    for d,t in posts(['d','tags']):
        delta=(day(d)-start)//7
        weekly[delta].update(tags(t))
    cumulative=Counter()
    vintage={}
    for d in weeks:
        index=(d-start)//7
        cumulative.update(weekly.pop(index-1,{}))
        if d<=start:
            current=sorted(cumulative,key=lambda t:(-cumulative[t],t))[:80]
        vintage[d]=current
    locked=vintage[start]
    assert locked==ref['topic_vocabulary'] and len(locked)==len(set(locked))==80
    universe=sorted(set().union(*vintage.values()))
    idx={t:i for i,t in enumerate(universe)}
    counts=np.zeros((day(cfg['cutoff'])-first,len(universe)),dtype='i4')
    creators=np.zeros_like(counts)
    last=None
    seen=set()
    for ch,d,t in posts(['ch','d','tags']):
        if ch!=last:
            seen.clear()
            last=ch
        i=day(d)-first
        for tag in tags(t)&idx.keys():
            k=idx[tag]
            counts[i,k]+=1
            if (i,k) not in seen:
                creators[i,k]+=1
                seen.add((i,k))
    eligible={}
    for d,s in zip(origins,cfg['tuning']):
        n=int((counts[d-first-56:d-first].sum(0)[[idx[t] for t in locked]]>=10).sum())
        assert n>=50 and n==ref['trends'][s]['eligible']
        eligible[s]=n
    write(Path('splits/topics.json'),dict(topics=locked,training_end='2019-06-09',seed=42,source='development post tags, deduplicated per post, frequency descending, lexical ties'))
    write(work/'vintage.json',dict(weeks=vintage,universe=universe))
    np.savez(work/'activity.npz',posts=counts,active=creators)
    report('topics.json',dict(eligible=eligible,sha256=hashlib.sha256(Path('splits/topics.json').read_bytes()).hexdigest()))
    print(eligible)
if __name__=='__main__':run()
