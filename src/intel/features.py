"""Visible histories only. The scorer owns the full-history label and IDs."""
from src.intel import *
from src.guard.prepare import partition,guard
from src.guard.archive import archive_path
from datetime import date
from itertools import groupby
import re,math
from statistics import median
from collections import deque
from src.ingest.acceptance import TOPIC,AVOID

plan_names=['last','med3','med5','med10','iqr','mad','slope','last_gap','gap_med','activity7','activity28','activity56','visible_n','visible_span','prior_title_size','prior_topic']
caption_names=plan_names+['weekday','chars','tokens','digit','question','overlap','title_topic']
strip=re.compile(r'https?://\S+|www\.\S+|@\S+|\bUC[\w-]{22}\b',re.I)
def clean(s):return strip.sub('',s).lower().strip()
def features(visible,previous,d,title=None):
    # visible has at most ten earlier outcomes in chronological order.
    values=[math.log1p(r[2]) for r in visible]
    times=[r[0] for r in visible]
    middle=median(values)
    ordered=sorted(values)
    def q(level):
        pos=(len(ordered)-1)*level
        k=int(pos)
        return ordered[k]+(pos-k)*(ordered[min(k+1,len(ordered)-1)]-ordered[k])
    t=sum(times)/len(times)
    denom=sum((x-t)**2 for x in times)
    gaps=[b[0]-a[0] for a,b in zip(previous,previous[1:])]
    prior=[r[3] for r in previous[-10:]]
    x=[values[-1]]+[median(values[-k:]) if len(values)>=k else np.nan for k in (3,5,10)]
    x.extend([q(.75)-q(.25),median(abs(v-middle) for v in values),sum((a-t)*b for a,b in zip(times,values))/denom if denom else np.nan,
              d-previous[-1][0],median(gaps),*[sum(r[0]>=d-w for r in previous) for w in (7,28,56)],len(values),times[-1]-times[0],sum(map(len,prior))/len(prior),sum(bool(TOPIC.search(s)) for s in prior)/len(prior)])
    if title is not None:
        text=clean(title)
        tokens=set(text.split())
        earlier=set(' '.join(prior).split())
        x.extend([(d+1)%7,len(text),len(text.split()),int(any(i.isdigit() for i in text)),int('?' in text),len(tokens&earlier)/max(1,len(tokens|earlier)),int(bool(TOPIC.search(text)))])
    return x

def histories(rows,d,n,planning=False):
    visible_from=d-lag-int(planning)
    a=np.searchsorted(rows[0],visible_from,side='right')
    b=np.searchsorted(rows[0],d,side='left')
    return rows[1][max(0,a-n):a],rows[1][:b]
def stream(dev,held):
    for b in pq.ParquetFile(archive_path('data/processed/posts.parquet')).iter_batches(columns=['ch','d','id','title','tags','views'],batch_size=settings['batch']):
        for ch,d,key,title,tags,v in zip(*(col.to_pylist() for col in b.columns)):
            if ch in held:continue
            if ch not in dev or d>=cfg['cutoff'] or d<cfg['start']:raise ValueError('Cohort/date violation')
            yield ch,(day(d),key,v,clean(title),title+' '+(tags or ''))

def ordered(records):
    return sorted(records,key=lambda x:(x[0],x[1]))

def publication_counts(days,d):
    # Reproduce the locked Stage 4 age bins, including exact 28-day boundaries.
    ages=d-days[days<d]
    return np.bincount(ages[ages<4*cfg['days']]//cfg['days'],minlength=4).tolist()

def build():
    dev,held=partition()
    assert len(dev)==1350 and len(held)==150
    rng=np.random.default_rng(settings['seed'])
    n=pq.ParquetFile(archive_path('data/processed/posts.parquet')).metadata.num_rows
    work=np.lib.format.open_memmap(tmp/'rows.npy',mode='w+',dtype='float64',shape=(n*2,len(caption_names)+5))
    seen=set()
    pos=0
    plans={}
    outcomes={}
    for ix,(ch,group) in enumerate(groupby(stream(dev,held),key=lambda t:t[0])):
        if ch in seen:raise ValueError('Recurrent creator')
        seen.add(ch)
        # Match the frozen post-level scorer on same-date ties. No ID is a feature.
        posts=ordered([row for _,row in group])
        days=np.array([p[0] for p in posts])
        bounds=np.searchsorted(days,days-lag,side='right')
        previous=np.searchsorted(days,days,side='left')
        for i,(d,key,v,title,_) in enumerate(posts):
            j=int(bounds[i])
            if j<10 or d>stop:continue
            before=int(previous[i])
            visible=posts[j-10:j]
            usual=median([r[2] for r in visible])
            y=math.log((v+1)/(usual+1))
            # Preserve exact y separately for scoring.
            for size in [10,int(rng.choice([3,3,3,4,5,6,7,8,9])) if d<start else 3]:
                short=visible[-size:]
                history=posts[max(0,before-56):before] if size==10 else short
                vector=features(short,history,d,title)
                vector[9:12]=[before-int(np.searchsorted(days,d-w)) for w in (7,28,56)] if size==10 else vector[9:12]
                work[pos]=[ix,d,size,y,usual,*vector]
                pos+=1
        # The spending replay independently freezes ascending IDs within newest day first.
        posts=sorted(posts,key=lambda r:r[1],reverse=True)
        posts.sort(key=lambda r:r[0])
        for day_s in cfg['tuning']:
            d=day(day_s)
            vis,prior=histories((days,posts),d,10,True)
            recent=prior[-cfg['history']:]
            if sum(x[0]>=d-cfg['days'] for x in recent)<cfg['activity']:continue
            if sum(bool(TOPIC.search(r[4])) for r in recent)<cfg['fit']*len(recent) or sum(bool(AVOID.search(r[4])) for r in recent)>cfg['avoid']*len(recent):continue
            if len(vis)<10:raise RuntimeError('No fallback')
            plans.setdefault(day_s,{})[ch]=dict(x=features(vis,prior[-56:],d),u=median([r[2] for r in vis]),counts=publication_counts(days,d))
            outcomes.setdefault(day_s,{})[ch]=[x[2] for x in sorted(posts,key=lambda x:(x[0],x[1])) if d<=x[0]<d+28][:3]
            plans[day_s][ch]['x'][9:12]=[sum(x[0]>=d-w for x in prior) for w in (7,28,56)]
        if ix%200==0:print('Creator index',ix,'rows',pos,flush=True)
    guard(seen,held)
    if seen!=dev:raise ValueError('Development roster')
    work.flush()
    (tmp/'n.txt').write_text(str(pos))
    (tmp/'labels.json').write_text(json.dumps(outcomes))
    (tmp/'dates.json').write_text(json.dumps(plans))
    print(pos,{d:len(v) for d,v in plans.items()})
if __name__=='__main__':build()
