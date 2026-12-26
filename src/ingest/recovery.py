"""Reconcile a separate audit database against a completed, read-only writer snapshot."""
from collections import Counter
from src.ingest.view_parser import whole

def initialize(db):
    db.executescript("""
        pragma cache_size=-65536;
        pragma temp_store=file;
        drop table if exists outcomes;
        create table outcomes(id text primary key,ch text,d text,views integer,crawl text,
            line integer,reason text,title_ok integer) without rowid;
    """)

def reconcile(db,scan):
    # The writer replays from the first line. The original IDs are the first
    # distinct retained videos in source order, not the first 8.2M physical lines.
    db.executescript("""
        pragma raw.cache_size=-65536;
        create index if not exists replay_order on outcomes(line);
    """)
    old=scan['prior']
    cutoff=db.execute('select line from outcomes order by line limit 1 offset ?',(old-1,)).fetchone() if old else (0,)
    boundary=cutoff[0] if cutoff else -1
    totals={'legacy':Counter(),'extension':Counter()}
    reasons={k:Counter() for k in totals}
    query="""select o.line,o.views,o.reason,o.title_ok,v.views,v.title,o.ch=v.ch and o.d=v.d
             from raw.videos v left join outcomes o on o.id=v.id"""
    for line,value,reason,title_ok,stored,title,match in db.execute(query):
        group='legacy' if line is not None and line<=boundary else 'extension'
        c=totals[group]
        c['rows']+=1
        if line is None or not match or reason=='sqlite_overflow':
            c['unexplained']+=1
            continue
        if stored is not None and (whole(stored) is None or stored!=value):
            c['unexplained']+=1
            continue
        if bool(title_ok)!=bool(isinstance(title,str) and title.strip()):
            c['unexplained']+=1
            continue
        if value is None:
            if reason not in ('missing','negative','nonfinite','fractional','non_numeric'):
                c['unexplained']+=1
                continue
            c['still_unusable_views']+=1
            reasons[group][reason]+=1
        elif stored is None:
            c['recovered_views']+=1
        else:
            c['already_valid']+=1
        if not title_ok:c['title_unusable']+=1
        if value is None or not title_ok:c['still_unusable_posts']+=1
        elif stored is None:c['recovered_posts']+=1
    distinct=db.execute('select count(*) from outcomes').fetchone()[0]
    passed=boundary>=0 and distinct==scan['retained'] and not scan['unknown_channel']
    report=dict(rule='Exact finite nonnegative whole count, signed SQLite integer storage. Both cohorts use view_parser.normalize.',legacy_last_source_line=boundary,distinct_source_ids=distinct)
    for label,expected in [('legacy',old),('extension',scan['inserted'])]:
        c=totals[label]
        accounted=sum(c[k] for k in ('already_valid','recovered_views','still_unusable_views'))
        passed=passed and c['rows']==expected==accounted and c['unexplained']==0
        report[label]={k:c[k] for k in ('rows','already_valid','recovered_views','still_unusable_views','title_unusable','recovered_posts','still_unusable_posts','unexplained')}
        report[label]['reasons']=dict(reasons[label])
    report['expected']={'legacy':old,'extension':scan['inserted']}
    report['passed']=bool(passed)
    return report

def require_recovery(evidence):
    audit=evidence['recovery']
    if not audit['passed']:raise RuntimeError('Unreconciled outcomes')
    if audit['expected']['legacy']!=8200000 or sum(audit['expected'].values())!=audit['distinct_source_ids']:
        raise RuntimeError('Source size mismatch')
    for group,n in audit['expected'].items():
        row=audit[group]
        if row['unexplained'] or row['rows']!=n or sum(row[key] for key in ('already_valid','recovered_views','still_unusable_views'))!=n or sum(row['reasons'].values())!=row['still_unusable_views']:
            raise RuntimeError('Incomplete reconciliation: '+group)
    if set(audit['expected'])!={'legacy','extension'}:raise RuntimeError('Unknown cohorts')
    if not audit['extension']['rows']:raise RuntimeError('Empty extension')
