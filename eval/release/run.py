"""Lead-controlled one-shot comparison. Versioned release transport and write-once checkpoints."""
import json,os,re
from pathlib import Path
from datetime import date,timedelta
from eval.release import gate
from eval.release.gate import need,checksum

def caption_model():
    """Archived Stage 5 single-caption reference for the legacy parity test.

    The one-shot runner calls intel.frozen() for all 9A predictions.
    """
    from src.intel.features import features,clean,day,caption_names
    from src.intel.fit import lgb,predict
    from src.intel import tmp,settings,np
    details=json.loads(Path('reports/stage5/verification.json').read_text())['results']['hashes']
    k=json.loads(Path('reports/stage5/grid.json').read_text())['results']['caption']['chosen']
    fit=[]
    for alpha in settings['alphas']:
        file=tmp/f'caption_{k}_{alpha}.txt'
        raw=file.read_bytes()
        need(checksum(raw)==details[file.name],'Weights changed')
        model=lgb.Booster(model_str=raw.decode('utf8'))
        need(model.feature_name()==caption_names,'Feature order changed')
        fit.append(model)
    tails=json.loads(Path('reports/stage5/evaluation.json').read_text())['results']['caption10']['choice']
    offsets=json.loads(Path('reports/stage5/production.json').read_text())['results']['parameters']['caption10'][tails]
    def infer(r,h):
        def pack(row):return day(row['date']),row['key'],row['visible_views'],clean(row['title'])
        d=day(r['date'])
        prior=list(map(pack,r['earlier']))
        v=features(list(map(pack,h)),prior,d,r['caption'])
        # The operator supplies the exact pre-date counts beyond the 56-post metadata horizon.
        v[9:12]=r['activity']
        q=sorted(float(predict(m,[v])[0]) for m in fit)
        return [q[0]-offsets[0],q[1],q[2]+offsets[1]]
    return infer

def validate_policy(policy,approval):
    from src.ingest.rules import cfg
    from src.llm.adapter import config
    visibility=json.loads(Path('config/visibility.json').read_bytes())
    need(policy['start']==cfg['cutoff'] and policy['end']==str(date.fromisoformat(policy['start'])+timedelta(days=55)),
         'Evaluation dates changed')
    need(policy['lag']==visibility['lag']==7 and visibility['policy']=='snapshot','Visibility changed')
    need(policy['seed']==42 and policy['per_stratum']==100 and policy['tag']==gate.TAG,'Sampling drift')
    need(policy['temperature']==config['temperature'] and config['model']==approval['model'],'Provider drift')
    need(approval['price_checked'] is True and approval['redaction_reviewed'] is True,'Disclosure review missing')
    policy['model']=config['model']


def prepare(data,policy,models,lo,early,review):
    from eval.release import intel,agents,campaign
    people,roster,histories,stats=data
    need(set(people)==set(roster)==set(histories) and len(people)>=50,'Roster mismatch')
    need(len(set(models['topics']))==len(models['topics'])==80,'Topic drift')
    need(len(models['interval'])==2 and models['scale']['cap']==.99,'Invalid corrections')
    need(date.fromisoformat(policy['end'])==date.fromisoformat(policy['start'])+timedelta(days=55),'Projection dates')
    need(all(rows and rows==sorted(rows,key=lambda r:r[:2]) for rows in histories.values()),'Invalid chronology')
    need(len({r[5] for rows in histories.values() for r in rows})>=2,'No swap donor')
    origins=[date.fromisoformat(policy['start'])+timedelta(weeks=i) for i in range(5)]
    pools=intel.candidates(histories,roster,policy)
    selected=intel.prepare_sample(pools,histories,policy,review)
    need(all(len(h)==10 for r,h in selected),'History mismatch')
    # No scoring, final Auditor random draws or API requests during preparation.
    ref=models.get('agents18') or agents.reference(histories,roster,lo,early)
    frozen=agents.forecasts(histories,models['topics'],origins,models['scout'])
    plans=campaign.allocate(histories,people,models,frozen,ref,lo)
    return dict(roster=roster,histories=histories,stats=stats,models=models,policy=policy,
                lo=lo,pools=pools,selected=selected,reference=ref,forecasts=frozen,plans=plans)


def preflight(approval):
    need(gate.phase.get()==('prepare',approval),'Preflight requires operator consent')
    from eval.release import projection,intel
    from src.ingest.rules import cfg
    from eval.release.paired import scrub
    policy=json.loads(Path('config/release_policy.json').read_bytes())
    if gate.TAG==gate.V2_TAG:
        policy=dict(policy,tag=gate.V2_TAG)
    validate_policy(policy,approval)
    models=intel.frozen()
    if gate.TAG==gate.V2_TAG:
        from src.intel.active import Caption,Agents,assets
        models['caption18']=Caption()
        assets('agents')
    data=projection.load(approval,policy)
    if gate.TAG==gate.V2_TAG:
        models['agents18']=Agents(data[1])
    reviewed=0
    def review(post,title):
        nonlocal reviewed
        # Operator checks free-text channel names which URL filtering cannot identify.
        cleaned=re.sub(r'\d{7,}',' ',title)
        try:default=scrub(cleaned)
        except PermissionError:default=''
        reviewed+=1
        print(f'[{reviewed}/200]',post[:12],ascii(default),flush=True)
        replacement=input('Enter to approve, or type a redacted title. CTRL+C cancels. ')
        return scrub(replacement or default)
    result=prepare(data,policy,models,date.fromisoformat(cfg['start']),
                   date.fromisoformat(cfg['tuning'][-1])-timedelta(days=365),review)
    result['approval']=approval
    return result


def evaluate(bundle,vault,seeds,send,charge,*,expires_at=None):
    from eval.release import intel,agents,campaign
    from eval.release.paired import benchmark,comparison
    from decimal import Decimal
    from src.planner.plan import NOTE
    policy=bundle['policy']
    histories=bundle['histories']
    roster=bundle['roster']
    to_json=lambda obj:json.dumps(obj,allow_nan=False,default=lambda v:v.item())
    def store(name,obj):
        content=to_json(obj).encode()
        with (vault/name).open('xb') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        return checksum(content)
    with (vault/'private.jsonl').open('x',encoding='utf8') as journal:
        def record(kind,content):
            journal.write(to_json(dict(kind=kind,data=content))+'\n')
            journal.flush()
            os.fsync(journal.fileno())
        record('inputs',dict(policy=policy,projection=bundle['stats'],approval_commit=bundle.get('approval',{}).get('commit')))
        report,cases=intel.score(bundle['pools'],histories,bundle['models'])
        record('intel_predictions',store('intel.json',cases))
        result=dict(note=NOTE,intel=report,projection=bundle['stats'],
                    uncertainty='1000 paired creator resamples, seed 42. Fixed forecasts, topic eligibility, flags and allocations. Overlapping dates. Auditor also includes draw intervals.',
                    trend=agents.trend_results(histories,bundle['models']['topics'],bundle['forecasts']),
                    spending=campaign.score(bundle['plans'],histories),
                    auditor=agents.auditor(histories,bundle['lo'],date.fromisoformat(policy['end'])+timedelta(days=1),
                                           bundle['reference'],seeds))
        record('local_results',store('local.json',result))
        charges=[]
        def metered(kind,payload):
            record(kind,payload)
            if kind=='response' and policy.get('tag')==gate.V2_TAG:
                # Preserve each completed request even if a later one fails.
                post=payload['post']
                need(re.fullmatch('[a-f0-9]{64}',post),'Invalid checkpoint key')
                record('checkpoint',dict(post=post,sha256=store('reply-'+post+'.json',payload)))
            if kind=='response' and payload['charge'] is not None:charges.append(Decimal(payload['charge']))
        if expires_at is not None:
            from eval.release.pacing import paced_sender
            send=paced_sender(send,expires_at,record,v2=policy.get('tag')==gate.V2_TAG)
        rows=benchmark(bundle['selected'],roster,policy,lambda row,h:cases[row['post']][0],send,charge,metered)
        record('paired_predictions',store('predictions.json',rows))
        result['paired']=comparison(rows,{k:v for k,(_,v) in cases.items()})
        result['paired'].update(model=policy['model'],prompt=policy['prompt'],cost_usd=str(sum(charges)))
        record('complete',dict(sha256=store('results.json',result),calls=len(charges)))
        return result


def release(bundle,vault):
    from src.llm.adapter import config,generate_raw,charge
    from datetime import datetime,timezone
    need(gate.phase.get()==('claimed',vault) and (vault/'evaluation.once').is_file() and os.getenv('FINAL')=='1','Unclaimed attempt')
    need(vault==gate.ROOT/'journal_v2' and bundle['policy']['tag']==gate.V2_TAG,'Wrong release journal')
    def send(prompt):
        need(datetime.now(timezone.utc)<datetime.fromisoformat(bundle['approval']['expires_utc']),'Approval expired')
        options={k:bundle['policy'][k] for k in ('temperature','maxOutputTokens','topP')}
        # Keep this approval check inside the transport, including after every wait.
        options['responseSchema']={'type':'OBJECT','properties':{'views':{'type':'INTEGER'}},'required':['views']}
        return generate_raw(prompt,60,options)
    return evaluate(bundle,vault,range(1000,1020),send,charge,
                    expires_at=datetime.fromisoformat(bundle['approval']['expires_utc']).timestamp())


def main():
    import argparse
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--preflight',action='store_true',help='Check readiness and exit before claiming the attempt')
    args=parser.parse_args()
    gate.TAG=gate.V2_TAG
    gate.execute(preflight,release,check_only=args.preflight)
    if args.preflight:
        print('Preflight passed. Attempt available. No provider requests.')
    else:
        print('Evaluation complete. Preserve the private journal and review results.json locally.')

if __name__=='__main__':main()
