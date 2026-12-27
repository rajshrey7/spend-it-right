"""Paired benchmark. Functions accept only operator-approved, redacted prediction rows."""
import json,math,random,statistics,re,time,unicodedata
from datetime import date
from collections import Counter,defaultdict
from pathlib import Path
from eval.release.gate import need

def integer(n):return type(n)==int and 0<=n<2**63

def scrub(caption):
    text=unicodedata.normalize('NFKC',caption)
    text=re.sub(r'(?i)(?:https?://|www\.|@|#)\S+|\S+@\S+|\b(?:UC[\w-]{22}|[\w.-]+\.[A-Za-z]{2,}\S*)\b',' ',text)
    text=' '.join(text.split())
    need(0<len(text)<=600 and not re.search(r'@|https?://|\d{7,}',text,re.I),'Manual redaction required')
    return text

def check_row(r,cohort,policy):
    need(type(r)==dict and set(r)=={'post','creator','date','caption','earlier','activity'},'Unexpected candidate field')
    need(r['creator'] in cohort and re.fullmatch('[0-9a-f]{64}',r['post']),'Invalid pseudonymous key')
    d=date.fromisoformat(r['date'])
    need(date.fromisoformat(policy['start'])<=d<=date.fromisoformat(policy['end']),'Outside signed dates')
    need(scrub(r['caption'])==r['caption'],'Caption must already be reviewed and stripped')
    activity=r['activity']
    need(len(activity)==3 and all(integer(v) for v in activity) and activity==sorted(activity),'Bad activity')
    rows=r['earlier']
    need(len(rows)<=56,'Maximum previous metadata length exceeded')
    seen=set();visible=[]
    for entry in rows:
        need(set(entry)=={'date','key','title','visible_views'},'History schema mismatch')
        key=entry['key']
        gap=(d-date.fromisoformat(entry['date'])).days
        need(type(key)==str and key and gap>0 and key not in seen and key!=r['post'] and type(entry['title'])==str,'Invalid earlier row')
        seen.add(key)
        if gap>=policy['lag']:
            if entry['visible_views'] is not None:
                need(integer(entry['visible_views']),'Nonnegative count required')
                visible.append(entry)
        else:need(entry['visible_views'] is None,'Recent outcome leak')
    need(rows==sorted(rows,key=lambda v:(v['date'],v['key'])),'History order violation')
    for count,span in zip(activity,[7,28,56]):
        visible_count=sum((d-date.fromisoformat(t['date'])).days<=span for t in rows)
        need(visible_count==min(len(rows),count),'Unverified dated counts')
    if len(rows)==56:need(len(visible)>=10,'Incomplete visible prefix; human check required')
    need(all(type(item['key']) is str for item in rows),'Opaque history keys required')
    return visible[-10:]

def choose(rows,roster,policy):
    pools=defaultdict(list); unique={}; inventory=Counter(); duplicates=0
    for row in rows:
        history=check_row(row,roster,policy)
        key=row['post']
        if key in unique:
            need(unique[key]==row,'Conflicting duplicate')
            duplicates+=1
            continue
        unique[key]=row
        if len(history)==10:
            inventory[row['creator']]+=1
            pools[roster[row['creator']]].append((row,history))
    return sample(pools,policy),dict(duplicates=duplicates,distinct=len(unique),eligible={k:inventory[k] for k in roster})

def sample(pools,policy):
    rng=random.Random(policy['seed'])
    selected=[]
    for name in ('seen','unseen'):
        choices=sorted(pools[name],key=lambda v:v[0]['post'])
        need(len(choices)>=policy['per_stratum'],'Insufficient posts in a stratum')
        selected+=rng.sample(choices,policy['per_stratum'])
    return selected

def prompt_for(r,h,policy):
    payload=dict(caption=r['caption'],date=r['date'],history=[t['visible_views'] for t in reversed(h)])
    return policy['prompt']+'\n'+json.dumps(payload,sort_keys=True,ensure_ascii=False)

def extract(obj):
    choices=obj.get('candidates',[])
    need(len(choices)==1 and choices[0]['finishReason']=='STOP','Incomplete generation')
    answer=''.join(p['text'] for p in choices[0]['content']['parts'] if not p.get('thought'))
    def unique(pairs):
        need(len(set(k for k,_ in pairs))==len(pairs),'Duplicate fields')
        return dict(pairs)
    if answer.strip().startswith('```'):
        match=re.fullmatch(r'\s*```(?:json)?[ \t]*\r?\n(.*?)\r?\n```\s*',answer,re.I|re.S)
        need(match is not None,'Bad fence')
        answer=match[1]
    parsed=json.loads(answer,object_pairs_hook=unique)
    need(type(parsed)==dict and set(parsed)=={'views'} and integer(parsed['views']),'Invalid count')
    return parsed['views']

def comparison(cases,outcomes):
    # Join only the 200 paired keys to the separately supplied outcome mapping.
    need(isinstance(outcomes,dict),'Sealed mapping expected')
    groups=defaultdict(list)
    missing=[]
    need(len({p['post'] for p in cases})==len(cases),'Repeated prediction')
    for p in cases:
        observed=outcomes.get(p['post'])
        if observed is None:
            missing.append(p['post']);continue
        need(integer(observed),'Bad hidden count')
        target=math.log((observed+1)/(1+p['usual']))
        scores=[abs(target-p[k]) for k in ('zero','caption','gemini')]
        for group in (p['stratum'],'all'):groups[group].append((p['creator'],scores))
    result={}
    for key,errors in groups.items():
        from eval.release.metrics import means
        result[key]=means(errors,['zero','caption','gemini'],1)
    intervals=[p['low']<=math.log((outcomes[p['post']]+1)/(p['usual']+1))<=p['high'] for p in cases if outcomes.get(p['post']) is not None]
    return dict(mae=result,observed_coverage=statistics.mean(intervals) if intervals else None,missing=missing,invalid=sum(r['invalid'] for r in cases),
                status='INCOMPLETE' if missing or len(cases)!=200 else 'COMPLETE')

def benchmark(selected,roster,policy,caption,send,charge,record):
    """One scored response per locked post. Only the transport handles throttling."""
    records=[]
    prepared=[]
    for row,h in selected:
        usual=statistics.median(t['visible_views'] for t in h)
        intel=caption(row,h)
        need(len(intel)==3 and all(math.isfinite(q) for q in intel),'Bad frozen predictions')
        prepared.append((row,h,usual,intel,prompt_for(row,h,policy)))
    need(Counter(roster[r[0]['creator']] for r in prepared)=={'seen':100,'unseen':100},'Unbalanced sample')
    need(len(prepared)==200 and len(set(r[0]['post'] for r in prepared))==200,'Wrong sample')
    record('locked',dict(ids=[r[0]['post'] for r in prepared]))
    for row,h,usual,intel,prompt in prepared:
        t=time.monotonic()
        record('request',dict(post=row['post'],time=time.time(),model=policy['model'],prompt=prompt))
        try:
            reply=send(prompt)
        except Exception as error:
            record('abort',dict(post=row['post'],time=time.time(),latency_ms=(time.monotonic()-t)*1000,kind=type(error).__name__,http_status=getattr(error,'code',None)))
            raise RuntimeError('Baseline stopped. Do not restart. Request evidence retained for private review.') from None
        meter=reply.get('usageMetadata',{})
        record('response',dict(post=row['post'],time=time.time(),latency_ms=(time.monotonic()-t)*1000,raw=reply,charge=charge(meter)))
        need(reply.get('modelVersion')==policy['model'],'Model version changed')
        need(charge(meter) is not None,'Usage unavailable; preserve the journal and stop for review')
        try:
            value=extract(reply)
            y=math.log((value+1)/(usual+1));invalid=False
        except (ValueError,KeyError,TypeError,PermissionError,IndexError):
            y=0.;invalid=True
        records.append(dict(post=row['post'],creator=row['creator'],stratum=roster[row['creator']],usual=usual,zero=0.,caption=intel[1],
                            low=intel[0],high=intel[2],gemini=y,invalid=invalid))
    return records
