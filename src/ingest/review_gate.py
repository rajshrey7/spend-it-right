"""Pre-tag checks. Stop for review on any missing evidence."""
from pathlib import Path
import json,csv,shutil,subprocess,sys
from src.guard.prepare import partition
from src.ingest.storage import pq
from src.ingest.rules import cfg
from src.guard.split import digest
from collections import Counter

def main():
    root=Path('splits/v2')
    out=Path('outputs')
    read=lambda name:json.loads((root/name).read_text())
    dev,held=partition()
    evidence=read('structure.json')
    r=read('acceptance.json')
    metrics=r['metrics']
    coverage=f"{metrics['raw_creators']:,}/{metrics['channels_in_reference']:,} ({metrics['coverage_pct']:.4f}%)"
    if evidence['stop_line']!=metrics['scan']['read'] or set(evidence['excluded'])&(dev|held):
        raise RuntimeError('Incomplete channel selected or checkpoint changed')
    if not all(r['checks'].values()) or metrics['pool']<4000 or not read('eligibility.json')['passed']:
        raise RuntimeError('Acceptance gate')
    if not held or len(held)!=round(len(dev|held)*.10):raise RuntimeError('Split size')
    spans=json.loads(Path('artifacts/reports/runs.json').read_text())
    if any(spans[x][1]>evidence['stop_line'] for x in dev|held):
        raise ValueError('Incomplete history')
    stats=Counter()
    with (root/'channel_runs.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['channel','first_line','last_line','runs','excluded_at_boundary'])
        for key,(a,b,n) in sorted(spans.items()):
            writer.writerow([key,a,b,n,int(key in evidence['excluded'])])
            stats[n]+=1
    if sum(stats.values())!=evidence['channels']:raise ValueError('Structural counts')
    shutil.copyfile(root/'channel_runs.csv',out/'channel_runs.csv')
    (root/'channel_runs.csv').unlink()
    bound=evidence['boundary']
    details=f"""Prefix coverage {coverage}. File order can bias topic and channel shares. Original malformed and skipped counts are unavailable. 

Inspected {evidence['lines']:,} physical lines for channel structure. {evidence['contiguous']:,} channels had one run and {evidence['repeated']:,} reappeared. Runs per creator and frequencies: {dict(stats)}. The stop at line {evidence['stop_line']:,} falls on {bound}, whose first line, final line and run count are {evidence['boundary_span']}. Excluded {len(evidence['excluded'])} crossing channels before sampling. All selected channels end at or before the stop. Topic-qualified pool after exclusion: {metrics['pool']:,}. The complete run ledger remains local in outputs/channel_runs.csv.

The writer rejected whole-valued decimal snapshots. The post-stop audit matched video, channel and date and retained exact nonnegative integral views, with no rounding. Pre-cutoff prefix quality counters: {evidence['stats']}. Only channel keys were examined outside the retained prefix.
"""
    (root/'structure.md').write_text(details,encoding='utf8')
    with (root/'unseen_creators.csv').open() as f:
        rows=list(csv.DictReader(f))
    if sorted(held)!=[x['ch'] for x in rows]:raise RuntimeError('Roster mismatch')
    roster='\n'.join('- '+ch for ch in sorted(held))
    note=Path('docs/DATA_NOTE.md').read_text(encoding='utf-8-sig').split('The previous split')[0]
    note+=f"""

## Expanded development cohort
{details}

The observed retained development range is {metrics['raw_dates']}. The observed crawl range is {metrics['crawl_span']}. The processed window spans {metrics['posts_dates'][1]} through {metrics['posts_dates'][2]}. There are {metrics['creators']:,} creators and {metrics['posts_dates'][0]:,} posts. Missing values: {metrics['missing']}. See manifest.json for frozen hashes. Selection across the development window can affect earlier dates.

Known gaps include lost or deleted posts, language and channel-size selection, category noise and unequal time to accumulate views. Legacy skips are unavailable. Cumulative crawl counts are a provisional proxy pending the mentor response.

## Unseen creators ({len(held)})
The list below must match the accompanying CSV byte-for-byte at the ID level. SHA-256 of the CSV is {digest(root/'unseen_creators.csv')}.

{roster}
"""
    (root/'DATA_NOTE.md').write_text(note,encoding='utf8')
    subprocess.run([sys.executable,'-m','src.guard.usual'],check=True)
    shutil.copyfile(root/'unseen_creators.csv',out/'unseen_creators.csv')
    score=read('PROVISIONAL.json')
    if score['status']!='PROVISIONAL' or not score['posts']:raise RuntimeError('Missing provisional results')
    summary=f"""
## PROVISIONAL usual-result baseline

Prefix coverage {coverage}. Tuning only (June 10 through July 7). The {len(held)} unseen creators were excluded. Snapshot policy with {score['lag_days']} days of delay, pending mentor review. Mean absolute error {score['mae']:.6f} across {score['posts']:,} posts by {score['creators']:,} creators. Empirical central 80% range {score['interval']} from training reference targets. Tuning coverage {score['coverage']:.2%}, mean width {score['mean_width']:.6f}. No fitted model.
"""
    (root/'visibility.json').write_bytes(Path('config/visibility.json').read_bytes())
    with (root/'report.md').open('a',encoding='utf8') as f:
        f.write('\n'+details+summary)
    note=note.replace('# Data note for review | Split v2 pending','# Data note for review | Split v2')
    note=note.replace('The earlier prefix covered 11.77% of the channel reference. Expanded coverage is pending.',f'Expanded coverage is {coverage}.')
    (root/'DATA_NOTE.md').write_text(note,encoding='utf8')
    for p in root.iterdir():shutil.copyfile(p,out/p.name)
    shutil.copyfile(root/'report.md',out/'Stage1.md')
    print(details,summary,flush=True)

if __name__=='__main__':main()
