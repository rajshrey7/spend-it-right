"""Only read scored development cases. Resample dates as matched blocks."""
import json
from pathlib import Path
from src.intel import np

def run(folder=Path('reports/stage8')):
    obj=json.loads((folder/'ablation.json').read_text())
    records=obj['rows']
    lines=['# Tuning replay | PROVISIONAL','',obj['note'],'',
           'Fixed 99th percentile, penalty 0.10, same deterministic fixture policy on all arms: restrict high distrust or borderline avoidance to one slot and retain relevance-only cases. Seeds 42 through 46. Altered histories are drawn once per date before budget eligibility, rounded to nearest creator. Three spikes, three deletions and four title swaps per complete ten, cycling through the remaining positions. Eligibility, first-slot scores, publication activity, brief match, creator topic mix and distrust are recomputed. The global dated forecast and clean historical reference stay locked. Any altered purchase earns zero. The 28-day windows overlap by 21 days.',
           '', 'Positive difference favors full. Paired 95% percentile intervals resample five entire dates with replacement 1,000 times and compare summed views. Because windows overlap and the sample is small these intervals describe replay variability only. Missing slots and altered purchases earn zero. Coverage is descriptive across five plans; repeated views are possible. The usual-result estimate uses its own historical interval with a training-only lower quantile. For the simulated usual range the empirical Intel errors are replaced by the baseline log outcomes.',
           '', '|Stress|INR|Variant|Views|Full less variant [95%]|Altered INR|Clean restrictions|Missing / slots|Inside|Mean width|',
           '|---|---:|---|---:|---|---:|---:|---|---|---:|']
    draws=np.random.default_rng(42).integers(0,5,(1000,5))
    for stress in [False,True]:
        for b in (600000,1000000):
            rows=[r for r in records if r['budget']==b and r['stress']==stress]
            def select(k):
                group=sorted([r for r in rows if r['mode']==k],key=lambda r:r['date'])
                assert len(group)==len(set(r['date'] for r in group))==5
                return group
            full=select('full')
            for name in dict.fromkeys(r['mode'] for r in rows):
                group=select(name)
                diff=np.array([a['views']-v['views'] for a,v in zip(full,group)])
                ci=np.quantile(diff[draws].sum(1),[.025,.975])
                def total(k):return sum(r[k] for r in group)
                coverage='—' if stress else str(total('covered'))+'/5'
                width='—' if stress else format(total('width')/5,',.0f')
                lines.append(f"|{stress}|{b}|{name}|{total('views'):,}|{diff.sum():+,} [{ci[0]:,.0f}, {ci[1]:,.0f}]|{total('altered_spend'):,}|{total('clean_flags')}|{total('missing')}/{total('slots')}|{coverage}|{width}|")
    lines.extend(['','|Date|Budget|Stress|Variant|Views|Spend|Altered spend|10th–90th|','|---|---:|---|---|---:|---:|---:|---|'])
    for r in records:
        interval='—' if r['stress'] else f"{r['p10']:,}–{r['p90']:,}"
        lines.append(f"|{r['date']}|{r['budget']}|{r['stress']}|{r['mode']}|{r['views']:,}|{r['spent']:,}|{r['altered_spend']:,}|{interval}|")
    (folder/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':run()

