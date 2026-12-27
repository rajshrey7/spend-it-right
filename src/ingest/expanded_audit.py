from pathlib import Path
import sqlite3,random,gzip,csv,json,sys
from collections import Counter
from datetime import date,timedelta
from src.ingest.storage import export,psutil
from src.ingest.acceptance import check_exports,TOPIC,AVOID
from src.ingest.rules import cfg as c
from src.guard.archive import require_archive
require_archive()
out=Path('outputs')
out.mkdir(exist_ok=True)
def save(name,header,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
def months(a,b):
    a,b=map(date.fromisoformat,(a,b))
    return (b.year-a.year)*12+b.month-a.month-int(b.day<a.day)


db=sqlite3.connect('artifacts/expanded_analysis.sqlite',uri=True)
db.executescript("pragma cache_size=-65536; pragma temp_store=file; attach database 'file:artifacts/stage1.sqlite?mode=ro' as raw; pragma raw.cache_size=-65536;")
with gzip.open(r'C:\spend-it-right\data\df_channels_en.tsv.gz','rt',encoding='utf8') as f:
    followers={r['channel']:r['subscribers_cc'] for r in csv.DictReader(f,delimiter='\t')}
den=Counter()
hits=Counter()
cats=Counter()
years=Counter()
first='9999'
last=''
invalid=0
for ch,d,cat,key in db.execute('select ch,d,cat,id from raw.videos'):
    if d>=c['cutoff']:raise ValueError('cutoff')
    if not key or not key.strip() or not ch or not ch.strip() or ch not in followers:
        invalid+=1
        continue
    first=min(first,d)
    last=max(last,d)
    years[d[:4]]+=1
    cats[cat]+=1
    den[ch]+=1
    hits[ch]+=int(cat in c['categories'])
evidence=json.loads((out/'structure.json').read_text())
excluded=set(evidence['excluded'])
db.execute("attach database 'file:artifacts/structure.sqlite?mode=ro' as verified")
pool=sorted(ch for ch,n in den.items() if ch not in excluded and hits[ch]*2>=n)
rng=random.Random(c['seed'])
if len(pool)<4000 or c['sample']!=4000:
    print('STOP after boundary exclusion',len(pool),'coverage %',100*len(den)/len(followers),flush=True)
    raise RuntimeError('Candidate minimum')
sample=rng.sample(pool,4000)
print('Retained',sum(den.values()),first,last,len(den),cats,years,len(pool),flush=True)
db.executescript('drop table if exists candidates; create table candidates(ch text primary key); drop table if exists posts; drop table if exists creators; create table creators(ch text primary key,followers integer,band integer,price integer);')
db.executemany('insert into candidates values(?)',[(ch,) for ch in sample])
db.execute("""create table posts as select v.id,v.ch,v.d,v.title,v.tags,o.views,v.cat
from raw.videos v cross join candidates s cross join verified.outcomes o
where v.ch=s.ch and o.id=v.id and o.ch=v.ch and o.d=v.d and o.views is not null and o.title_ok=1 and v.d>=? and v.d<? and trim(v.id)<>'' and length(trim(v.title))>0""",(c['start'],c['cutoff']))
db.execute('create index creator_history on posts(ch,d,id)')
qualified=[ch for ch,n,a,b in db.execute('select ch,count(*),min(d),max(d) from posts group by ch order by ch') if n>=c['minimum'] and months(a,b)>=12]
selected=rng.sample(qualified,min(len(qualified),c['keep']))
for ch in selected:
    count=int(followers[ch])
    band,price=max(pair for pair in c['bands'] if count>=pair[0])
    db.execute('insert into creators values(?,?,?,?)',(ch,count,band,price))
db.execute('delete from posts where ch not in (select ch from creators)')
db.commit()
print('Selected',len(selected),flush=True)
peak=export(db)
report=out/'acceptance.json'
check_exports(Path('data/processed'),report)
r=json.loads(report.read_text())
checks=r['checks']
m=r['metrics']
m['crawl_span']=db.execute('select min(o.crawl),max(o.crawl) from posts p cross join verified.outcomes o where p.id=o.id and o.crawl<>? and length(o.crawl)=10',('None',)).fetchone()
details=[[ch,n,a,b,months(a,b),band,price,hits[ch],den[ch],hits[ch]/den[ch]] for ch,n,a,b,band,price in db.execute('select ch,count(*),min(d),max(d),band,price from posts join creators using(ch) group by ch order by ch')]
save('creators.csv',['channel','posts','first','last','months','band','price','matching','denominator','share'],details)
examples={True:[],False:[]}
for day in c['tuning']:
    start=(date.fromisoformat(day)-timedelta(days=c['days'])).isoformat()
    eligible=0
    for ch in sorted(selected):
        rows=list(db.execute('select d,title,tags from posts where ch=? and d<? order by d desc,id limit ?',(ch,day,c['history'])))
        active=sum(d>=start for d,t,tags in rows)
        texts=[t+' '+(tags or '') for d,t,tags in rows]
        good=sum(bool(TOPIC.search(t)) for t in texts)
        bad=sum(bool(AVOID.search(t)) for t in texts)
        reasons=[]
        if active<c['activity']: reasons.append('low activity')
        if good<len(rows)*c['fit']: reasons.append('low topic share')
        if bad>len(rows)*c['avoid']: reasons.append('avoid threshold exceeded')
        fit=not reasons
        eligible+=fit
        if len(examples[fit])<20 and active>=c['activity'] and all(row[1]!=ch for row in examples[fit]):
            examples[fit].append([day,ch,active,good,bad,len(rows),', '.join(reasons) or 'activity and fit passed',rows[0][1]])
    assert eligible==m['preliminary_eligible'][day]
for flag,name in [(True,'accepted'),(False,'rejected')]:
    save(name+'.csv',['date','channel','active','relevant','avoided','history','reason','latest_title'],examples[flag])
    checks[name]=len(examples[flag])==20
checks['category']=bool(details) and all(x[-1]>=.5 for x in details)
checks['sample']=len(sample)==c['sample']
checks['required']=all(m['missing'][table][key]==0 for table,keys in [('posts',['id','ch','title','views','d']),('creators',['followers'])] for key in keys)
peak=psutil.Process().memory_info().peak_wset
checks['audit_memory']=peak<8*1024**3
m.update(peak_bytes=peak,raw_dates=[first,last],raw_posts=sum(den.values()),invalid_ids=invalid,raw_creators=len(den),channels_in_reference=len(followers),top10_posts=sum(n for _,n in den.most_common(10)),largest=den.most_common(1),categories=dict(cats),years=dict(years),pool=len(pool),sample=len(sample),qualified=len(qualified),matching=sum(hits.values()))
m['coverage_pct']=100*len(den)/len(followers)
m['scan']=json.loads(db.execute('select stats from raw.checkpoint where k=1').fetchone()[0])
m['structure']=evidence
m['before_exclusion']=sum(hits[ch]*2>=n for ch,n in den.items())
checks['boundary']=not excluded.intersection(sample)
checks['pool_reconciled']=m['before_exclusion']==m['scan']['candidates'] and m['raw_posts']==m['scan']['retained']
checks['ingestion_memory']=m['scan']['peak_bytes']<8*1024**3
r['limitations']=f"File-order prefix covering {m['coverage_pct']:.4f}% of reference channels. Original skipped/malformed counts unavailable. New counters include legacy replay. Eligibility is preliminary."
report.write_text(json.dumps(r,indent=2))
db.close()
if not all(checks.values()): raise SystemExit('Stage 1 failed. Review before proceeding.')
print(json.dumps(r,indent=2))

