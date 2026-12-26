"""Write the scorecard with PROVISIONAL context and paired differences."""
from pathlib import Path
import json,csv,shutil,hashlib,sys
from src.intel import out,settings,tmp,save,day,lag,stop,cfg
from src.intel.fit import matrix
import numpy as np

def read(name):return json.loads((out/name).read_text())['results']
def records(name):
    with (out/name).open() as f:return list(csv.DictReader(f))
def pct(v):return f'{100*v:.2f}%'
def ci(v,scale=1):
    return f'{v[0]*scale:.4f} [{v[1]*scale:.4f}, {v[2]*scale:.4f}]'
def generate():
    trained=read('grid.json')
    metrics=read('evaluation.json')
    evidence=read('evidence.json')
    scale=read('production.json')
    manifest=json.loads(Path('splits/v2/manifest.json').read_text())
    lines=['# PROVISIONAL | Stage 5 development report','',f"Seed 42. Frozen v2. Channel prefix coverage {manifest['coverage_pct']:.4f}%. Multi-date snapshot exception pending mentor ruling. File-order bias, incomplete original skip counts, differing accumulation times, overlapping campaigns and selection across the development window limit interpretation. No official unseen or final targets.",'']
    def section(name):lines.extend(['','## '+name,''])
    section('PROVISIONAL | Review decision')
    full=metrics['caption10']
    for label,score in [('Model-choice window',full['tuning']['model']),('Forward rehearsal',full['honest']['raw'])]:
        delta=score['baseline_minus_mae']
        verdict='The paired interval is above zero.' if delta[1]>0 else 'The paired interval includes zero. An improvement over always-zero is inconclusive here.'
        lines.append(f"{label}. Caption MAE improvement {ci(delta)}. {verdict}")
        lines.append('')
    lines.append('Independent reconstruction matched every training and tuning target through July 7 to the frozen scorer. Creator IDs are grouping keys outside the feature matrix. The 150 official held-out creators stayed sealed. The June 10 strict availability gate makes June 2 the last publication used by the fitted predictors.')
    section('PROVISIONAL | Status and dates')
    m=evidence['masks']
    lines.extend([f"Development only. Both models fit {m['train_rows']:,} rows including partial-history copies from {m['train_creators']:,} creators. Training publications stop June 9 or earlier. The conservative June 10 plan availability gate ends June 2. Tuning spans June 10–July 7. Final correction rows span July 8–28 ({m['calibration']:,} targets from {m['cal_creators']:,} creators). July 29–August 4 is outside every fit. No coverage score uses the rows which supplied its correction.",'','Caption is the scored mode. Plan omits target text. Risk replay uses plan only. Tuning uses selected models, so these numbers are optimistic. For an independent diagnostic, only June 10–13 selected temporary configurations. June 20–24 supplied the temporary correction and July 1–7 supplied the scores. The rehearsal is a single diagnostic and never supplies production corrections.'])
    section('PROVISIONAL | Paired creator bootstrap')
    lines.append('Post-weighted estimates with 95% percentile CIs from 1,000 whole-creator draws. Models are fixed within draws. Differences use the same draws. Positive MAE difference favors LightGBM. Width is in natural-log units. Width and coverage use sorted quantiles. Zero uses training percentiles for the challenge reference. The forward rehearsal uses strictly mature training labels for the baseline.')
    table=[]
    for mode,x in metrics.items():
        for sample in ['tuning','honest','cold']:
            obj=x[sample]
            for strategy,row in obj.items():
                if not isinstance(row,dict):continue
                entry=dict(status='PROVISIONAL',prefix_pct=manifest['coverage_pct'],mode=mode,period=sample,strategy=strategy,rows=obj['rows'],creators=obj['creators'])
                for k,v in row.items():
                    for lab,num in zip(['value','lo','hi'],v):entry[k+'_'+lab]=num
                table.append(entry)
    with (out/'scorecard.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in table))))
        w.writeheader()
        w.writerows(table)
    for sample,title in [('tuning','June 10–July 7 | Model-choice rows'),('honest','July 1–7 | Independent forward rehearsal'),('cold','June 10–July 7 | Five-fold creator holdout proxy')]:
        section('PROVISIONAL | '+title)
        lines+=['| Mode and history | Method | Posts / creators | MAE | Zero MAE minus method | Coverage % | Mean width |','|---|---|---:|---|---|---|---|']
        for mode,x in metrics.items():
            obj=x[sample]
            for method,row in obj.items():
                if not isinstance(row,dict):continue
                if method=='zero' and mode!='caption10':continue
                diff=ci(row['baseline_minus_mae']) if method!='zero' else '—'
                lines.append(f"| {mode} | {method} | {obj['rows']} / {obj['creators']} | {ci(row['mae'])} | {diff} | {ci(row['coverage'],100)} | {ci(row['width'])} |")
        if sample=='cold':
            lines+=['','The proxy uses fixed 15-leaf fits. A creator belongs to exactly one excluded validation fold. The actual held-out 150 remain sealed. Only three earlier records reach the restricted predictor. The denominator is ten in the scorer.']
            for k in ['caption','plan']:lines.append(f"- {k} proxy three minus full MAE: {ci(evidence[k]['proxy_short_minus_full'])}.")
    section('PROVISIONAL | Tail balance')
    lines+=['Volatility is the earlier log-view IQR with cutpoints from mature training histories. Weekly groups start June 10, 17, 24 and July 1. Trigger separate tails if any tuning group exceeds a three-point tail gap. Rehearsal estimates cannot be used to change this choice. Values for each tail are miss rates. Calibration uses finite-sample ranks with nonnegative widening. No calibration-row coverage is reported.','', '| Mode | Interval | Group | Posts | Below | Above | Inside | Width |','|---|---|---|---:|---:|---:|---:|---:|']
    tails=[]
    for mode,x in metrics.items():
        for method,groups in dict(raw=x['tuning_groups'],**x['rehearsal_groups']).items():
            for r in groups:
                tag=['Jun 10','Jun 17','Jun 24','Jul 1'][r['group']] if r['by']=='week' else ['low','middle','high'][r['group']]
                lines.append(f"| {mode} | {method} | {tag} | {r['rows']} | {pct(r['below'])} | {pct(r['above'])} | {pct(r['coverage'])} | {r['width']:.4f} |")
                tails.append(dict(status='PROVISIONAL',prefix_pct=manifest['coverage_pct'],model=mode,variant=method,label=tag,**r))
    with (out/'tails.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=tails[0].keys())
        writer.writeheader()
        writer.writerows(tails)
    section('PROVISIONAL | Frozen corrections')
    for k,v in metrics.items():
        correction=v['interval_corrections'][v['choice']]['production']
        lines.append(f"- {k}: {v['choice']}, corrections {correction}, calibration n={v['calibration_rows']}, presort crossed rows on tuning {v['crossings']}.")
    lines+=['','Smearing uses only forward errors, capping exp(y minus predicted median) before averaging within dispersion terciles. The two forward blocks begin February 1 and April 1. The production correction additionally includes independent July 8–28 residuals for the frozen model. No tuning labels used for model choice enter that mean.']
    for v in scale['OOF']:
        lines.append(f"- Cap {100*v['cap']:g}%: threshold {v['limit']:.4f}, group factors {[round(a,5) for a in v['S']]}, n={v['rows']}.")
    section('PROVISIONAL | Monthly drift')
    monthly=records('monthly.csv')
    lines+=['![Monthly log ratio](drift.png)','','| Month | Posts | Creators | p10 | Median | p90 | Paired median change |','|---|---:|---:|---:|---:|---:|---:|']
    for row in monthly:
        lines.append('| '+' | '.join(row[k] for k in ('month','posts','creators','p10','p50','p90','paired_month_change'))+' |')
    lines.append('June and the first week of July move in opposite directions in the paired-creator comparison. The partial July month and single cumulative view measurement limit inference about view age.')
    section('PROVISIONAL OPTIMISTIC | Budget and volatility sensitivity')
    risk=read('risk.json')
    rows=records('plans.csv')
    keys={(r['date'],int(r['budget']),float(r['cap']),float(r['risk'])) for r in rows}
    expected={(d,b,c,r) for d in cfg['tuning'] for b in (600000,1000000) for c in settings['caps'] for r in settings['lambda']}
    if keys!=expected or len(rows)!=len(expected):
        raise ValueError('Planner grid is incomplete or contains repeated allocations')
    for r in records('sensitivity.csv'):
        matches=[p for p in rows if all(p[k]==r[k] for k in ('budget','cap','risk'))]
        for k in ('views','spent','missing','purchased'):
            if sum(int(p[k]) for p in matches)!=int(r[k]):
                raise ValueError(f'Planner totals disagree for {k}')
    lines+=[f"Selected positive penalty {risk['selected']} with a 99% cap from dates whose full outcomes mature before August 5: {risk['available_dates']}. Index values: {risk['indices']}. The retrospective winner on all five dates was {risk['optimistic_five_dates']}. These are development choices, not independent wins. No chosen penalty was retroactively assigned. The two budgets share a rating computed by adding each total divided by its matching follower comparison.",'','Each historical solve uses the precommitted 15-leaf plan candidate. Features, multipliers and activity were locked before outcomes. The raw q10 supplies the low proxy before production calibration. Sums of low estimates are risk proxies only. Four earlier blocks estimate publication probabilities. A missing purchased post earns zero. Adjacent evaluation windows overlap by 21 days. Terminal labels from July 29 through August 4 serve replay scoring only.','','| Cap | Lambda | INR budget | Total views | Worst date views | Downside gap | Unfilled | Max spend share |','|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in records('sensitivity.csv'):
        lines.append(f"| {row['cap']} | {row['risk']} | {int(row['budget']):,} | {int(row['views']):,} | {int(row['worst_window']):,} | {float(row['downside_gap']):,.0f} | {pct(float(row['zero_slots_rate']))} | {pct(float(row['max_share']))} |")
    reference=json.loads(Path('reports/stage3/scores.json').read_text())['totals']
    lines.extend(['','The replay retains the Stage 4 publication probability convention, including publications exactly 28, 56 and 84 days before the plan. Strict outcome availability still applies to the estimated views.'])
    lines.extend(['','| Budget (INR) | Selected replay views | Stage 3 usual views | Most-followed views |','|---:|---:|---:|---:|'])
    for row in records('sensitivity.csv'):
        if float(row['cap'])==risk['cap'] and float(row['risk'])==risk['selected']:
            refs=reference[row['budget']]
            lines.append(f"| {int(row['budget']):,} | {int(row['views']):,} | {refs['usual']:,} | {refs['followers']:,} |")
    lines+=['','See plans.csv for all date-level spend, actual, missing-slot and low-end estimates. The planner API and UI remain unchanged until review. No Stage 6 agents or LLM requests.']
    (out/'report.md').write_text('\n'.join(lines),encoding='utf8')
if __name__=='__main__':generate()
