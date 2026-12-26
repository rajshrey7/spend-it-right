"""Build the Stage 6 review from measured reports only."""
from src.trend.data import *
from shutil import copyfile

def read(name):return json.loads((out/name).read_text(encoding='utf8'))['results']

def run():
    destination=out/'models'
    destination.mkdir(exist_ok=True)
    for name in ['ridge.json','topic-lightgbm.txt',*[f'{mode}-{alpha}.txt' for mode in ('caption','plan') for alpha in (.1,.5,.9)]]:
        copyfile(work/name,destination/name)
    scout=read('scout.json')['dates']; intel=read('intel.json'); auditor=read('auditor.json')
    lines=['# Stage 6 development review — PROVISIONAL','',
           f"Prefix coverage {ref['coverage_pct']:.4f}%. Collection-window ruling pending. Development only. The 150 unseen creators and final seeds remain sealed.",
           '', '## Topic forecasts','',
           'Weekly counts use publications strictly before the origin. Historical training vocabularies are selected as of their own origin. Both models use only previously completed 28-day labels; the tuning-period fits and model choice are locked at June 10. Ridge supplied the Intel feature based on earlier completed origins.',
           '', '| Date | Eligible | Ridge | LightGBM | Last-month | Random |','|---|---:|---:|---:|---:|---:|']
    for date,s in scout.items():
        lines.append(f"| {date} | {s['eligible']} | {s['ridge']} | {s['lightgbm']} | {s['last_month']} | {s['random']} |")
    lines.extend(['','## Intel feature ablation','',
        'Each fit adds one dated topic score to the existing feature matrix. Caption uses mean forecast over matched title topics. Plan uses a topic-frequency-weighted forecast over earlier posts. Missing matches or insufficient forecast history receive a neutral zero log-growth score. Full and three-to-nine-post training copies match Stage 5. Predictions here use ten visible posts. Coverage uses raw tuning quantiles. The separate final interval corrections end July 28.',
        '', '| Mode | Posts | Nonzero topic scores | No-trend MAE | Full MAE | Paired MAE gain [95% CI] | Coverage, no-trend / full | Width, no-trend / full |',
        '|---|---:|---:|---:|---:|---|---|---|'])
    for mode,s in intel['scores'].items():
        base=s['intel_no_trend'];full=s['intel_full']
        p,lo,hi=full['baseline_minus_mae']
        lines.append(f"| {mode} | {s['rows']} | {s['nonzero_trend_rows']} | {base['mae'][0]:.5f} | {full['mae'][0]:.5f} | {p:.5f} [{lo:.5f}, {hi:.5f}] | {base['coverage'][0]:.2%} / {full['coverage'][0]:.2%} | {base['width'][0]:.4f} / {full['width'][0]:.4f} |")
    lines+=['','Positive gain means lower MAE with the topic feature. Intervals resample whole creators in 1,000 paired draws. Weekly MAE and remaining bootstrap metrics are in intel.json.',
        '', '## Spending replay','', 'Cap 99%, risk penalty 0.10. Both variants solve the same budgets with the frozen publication probabilities, eligible creators and limits. Full estimates its own forward residual correction. All five 28-day windows overlap their neighbors by 21 days.',
        '', '| Date | INR budget | No-trend views | Full views | Difference |','|---|---:|---:|---:|---:|']
    for r in intel['replay']:
        lines.append(f"| {r['date']} | {r['budget']:,} | {r['intel_no_trend']:,} | {r['intel_full']:,} | {r['delta']:+,} |")
    for b in [600000,1000000]:
        sub=[r for r in intel['replay'] if r['budget']==b]
        a,z=[sum(r[k] for r in sub) for k in ['intel_no_trend','intel_full']]
        lines.append(f"| **Five-window total** | **{b:,}** | **{a:,}** | **{z:,}** | **{z-a:+,}** |")
    lines+=['','## Auditor','',
        'Each of 100 matched draws contains three spikes, three deletions and four swaps among 50 creators. The two methods each flag ten. The percentile reference uses clean histories ending a year earlier. Gap scoring includes observation-window edges, so naturally late arrivals or early departures can also score highly. Title swaps use cosine similarity against earlier title word counts.',
        '', '| Method | Spikes | Deletions | Swaps | Hits | False positives |','|---|---:|---:|---:|---:|']
    for k,s in auditor['summary'].items():
        lines.append(f"| {k} | {s['spike']:.2f} | {s['deletion']:.2f} | {s['swap']:.2f} | {s['total']:.2f} | {10-s['total']:.2f} |")
    gate='met' if auditor['summary']['auditor']['total']>=6 else 'missed'
    lines+=['',f'The revised Auditor {gate} the 6/10 development gate. The same development draws informed the revision. See auditor.json for seed-bootstrap intervals and auditor_misses.json for the original missed cases. The final seeds remain sealed.',
       '', '## Human annotation pending','',
       'Give each reviewer an independent copy of brief_titles.csv. For each row mark gaming-headset relevance and violence/adult content separately. Resolve disagreements after both reviewers finish. Preserve row order and the original three columns when returning labels. The 100-title calibration and 100-title audit subsets use disjoint creators. The stratified sample enriches potential positives; use sampling weights for population estimates. The 40% relevance and 10% exclusion rules remain frozen.',
       '', '## Reproduce','',
       'From the repository root with the Stage 5 Python 3.11 environment and verified exports, run the stage6 modules in order: topics, scout, join, intel, auditor, blind, verify, review. Run python -m unittest discover -s tests -p test_stage6.py. The saved fits are under work/stage6.']
    lines+=['','The models directory contains the locked Ridge scaler and weights, the LightGBM topic comparator and the six fitted Intel quantile models. intel.json contains the interval and residual corrections. The historical plan replay used the precommitted 15-leaf setting; production Intel used the frozen Stage 5 model-choice settings.']
    (out/'review.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':run()
