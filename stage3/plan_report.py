from pathlib import Path
import json, csv,shutil
root=Path('reports/stage3')
out=Path('outputs/stage3')
read=lambda name:json.loads((root/name).read_text())
s=read('scores.json')
counts=read('brief_counts.json')['counts']
plans=s['plans']
rows=list(csv.DictReader((root/'limits.csv').open()))
assert len(rows)==20
report=['# Stage 3 review | PROVISIONAL','',f"Seed 42, v2. Development creators 1,350. Held out 150. The file-order prefix covers {s['coverage_pct']:.4f}% of channel references. Prefix bias and missing legacy skip counts remain. Mentor decision on snapshot visibility pending.",'','Each date starts a 28-day window. Adjacent windows share 21 days. Sum across windows counts outcomes repeatedly. These are historical crawl views on the purchased posts, not incremental reach.','']
for b in s['totals']:
    report+=['## INR '+f'{int(b):,}','','| Date | Planner | Most followed | Difference |','|---|---:|---:|---:|']
    for day,p in plans.items():
        x,y=[p[b][name]['views'] for name in ('usual','followers')]
        report.append(f'| {day} | {x:,} | {y:,} | {x-y:+,} |')
    x,y=[s['totals'][b][k] for k in ('usual','followers')]
    report.append(f'| Total | {x:,} | {y:,} | {x-y:+,} |')
    report.append('')
    for name in ('usual','followers'):
        vals={day:p[b][name]['views'] for day,p in plans.items()}
        assert sum(vals.values())==s['totals'][b][name]
        print(b,name,sorted([(d,round(v/sum(vals.values())*100,2)) for d,v in vals.items()],key=lambda x:-x[1])[:2])
        peak=max(vals,key=vals.get)
        report.append(f"{name} had its largest contribution on {peak} with {vals[peak]/sum(vals.values()):.2%} of its five-window total.")
    report.append('')
report+=['## Alternative briefs','','| Date | Headset | Sunscreen | Snack |','|---|---:|---:|---:|']
for day in plans:report.append('| '+day+' | '+' | '.join(str(counts[k][day]) for k in ('headset','sunscreen','snack'))+' |')
report+=['','Only the keywords changed. The earlier 30 posts need at least 40% topic matches and at most 10% avoidance matches, plus three posts in the prior 28 days. Matching titles and tags is a preliminary screen. Age, employment and purchase behavior are unverified. Broad terms such as review can overstate relevance. Avoidance words cannot verify claim safety. Below 100 triggers a review. No optimizer was run for the alternative briefs.','','## Allocation and split verification','','All 20 gaming-headset plans passed an independent allocation check and matched the saved scores. The CSV lists spend and the maximum per-creator share for each. The three development partitions, baseline histories, eligible sets and selected IDs were disjoint from the 150 held-out creators.']
for f in [root,out]:
    (f/'pre_stage4.md').write_text('\n'.join(report),encoding='utf8')
for file in ('limits.csv','brief_counts.json','Stage4-plan.md'):shutil.copyfile(root/file,out/file)
print((out/'pre_stage4.md').resolve())

