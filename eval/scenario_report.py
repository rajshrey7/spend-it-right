"""Publish aggregate development-only sensitivity tables from recorded purchases."""
import json
from pathlib import Path
from src.planner.portfolio import snapshots,simulate
from statistics import mean

out=Path('reports/stage10')


def generate():
    replay=json.loads((out/'visibility.json').read_bytes())
    scores=json.loads((out/'intel.json').read_bytes())
    archive=json.loads(Path('reports/stage8/ablation.json').read_bytes())
    rows=replay['rows']
    risk=[]
    for p in archive['rows']:
        if p['mode']!='full' or p['stress']:continue
        record=simulate(p['order'],snapshots()[p['date']],target=p['expected'])
        assert (record['p10'],record['p90'])==(p['p10'],p['p90'])
        ref=next(x for x in rows if x['budget']==p['budget'] and x['delay']==7)
        assert ref['views'][ref['dates'].index(p['date'])][0]==p['views']
        risk.append(dict(date=p['date'],budget=p['budget'],**record))
    assert len(risk)==10
    replay['risk']=risk
    (out/'visibility.json').write_text(json.dumps(replay,indent=2),newline='\n')
    lines=['# Tuning visibility stress | PROVISIONAL',
           '16.715% prefix. The 2019-09-29 snapshot anchor assumes one date for a 29 October to 23 November crawl. All comparisons use development creators and the same five overlapping windows. These inference delays keep the original training, topics, detector reference distribution, seven-day artifact selection and planner penalty fixed. A full historical retraining experiment would require new models.',
           'Planning excludes views dated on or after origin minus lag. Intel accepts outcomes at least the specified age on the publication date. Publication counts, earlier text and activity retain their timestamps. The usual result and label denominator move together. The planner recomputes the mature residual multiplier under each delay. Temporal scoring uses the same publication outcomes. Each stress run varies inference-time visibility. The single-snapshot assumption remains provisional.',
           '## Five-date views',
           'Full uses the matched deterministic tuning resolver. The official planner uses the median of ten visible results and baseline interval with all three agents disabled. The follower method uses round-robin purchases. Each date and budget shares eligibility. Monetary units are INR.',
           '|Days|Budget|Full|Planner|Followers|Full minus planner|Omissions won vs both|','|---|---|---|---|---|---|---|']
    for r in rows:
        a,b,c=r['total']
        wins=sum(v>max(u,f) for v,u,f in r['omit'])
        lines.append(f"|{r['delay']}|{r['budget']:,}|{a:,}|{b:,}|{c:,}|{a-b:+,}|{wins}/5|")
    lines.extend(['## Frozen Intel on tuning posts',
                  'Mean absolute log error and raw sorted quantile coverage. No July calibration labels enter the scores.',
                  '|Days|Posts|Zero|Caption|Plan|Caption coverage|Plan coverage|','|---|---|---|---|---|---|---|'])
    for lag,s in scores.items():
        a,b=s['caption'],s['plan']
        lines.append(f"|{lag}|{s['rows']}|{s['usual']:.6f}|{a['mae']:.6f}|{b['mae']:.6f}|{a['coverage']:.2%}|{b['coverage']:.2%}|")
    lines.extend(['## Omit each date',
                  'Each entry is full minus planner across the four remaining origins. Overlap makes these diagnostics dependent. The JSON includes totals for all three methods for every omission.',
                  '|Days|INR|'+ '|'.join(rows[0]['dates'])+'|','|---|---|---|---|---|---|---|'])
    for r in rows:
        lines.append(f"|{r['delay']}|{r['budget']:,}|"+'|'.join(f'{v-u:+,}' for v,u,f in r['omit'])+'|')
    lines.extend(['## Portfolio risk at seven days',
                  'Exploratory only. The simulated central 80% covered 5/10 plans. Downside counts draws below forecast. Expected shortfall measures the mean forecast gap in the worst tenth of 2,000 draws. Independent creators and empirical residuals can understate shared shocks.',
                  '|Origin|INR|Expected|Downside|Worst tenth mean views|Expected shortfall|','|---|---|---|---|---|---|'])
    for r in risk:
        lines.append(f"|{r['date']}|{r['budget']:,}|{r['target']:,.0f}|{r['downside']:.2%}|{r['es']:,.0f}|{r['shortfall']:,.0f}|")
    for budget in (600000,1000000):
        subset=[r for r in risk if r['budget']==budget]
        lines.append(f"\nAt INR {budget:,}, mean downside was {mean(r['downside'] for r in subset):.2%} and average expected shortfall was {mean(r['shortfall'] for r in subset):,.0f} views.")
    (out/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    generate()
