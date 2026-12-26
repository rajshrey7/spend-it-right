"""Lead-controlled one-shot benchmark. No outcome reader, development fallback or automatic retry."""
import json,os,re
from collections import Counter
from pathlib import Path
from datetime import date,timedelta
from eval.release.gate import unlock,need,checksum
from eval.release.paired import choose,benchmark

def caption_model():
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

def main():
    # No provider imports, private inputs or model loads before authorization.
    package,approval,vault=unlock()
    # The authorized environment uses only its reviewed interpreter; never import local dependency overlays.
    from src.llm.adapter import config,generate_raw,charge
    # Keep local work/deps and raw data off the isolated release machine.
    from importlib.metadata import version
    for pin in Path('requirements.txt').read_text().splitlines():
        if '==' in pin:
            package_name,number=pin.strip().split('==')
            need(version(package_name)==number,'Pinned environment mismatch')
    policy=json.loads(Path('config/release_policy.json').read_text())
    baseline=json.loads(Path('config/base.yaml').read_text())
    visibility=json.loads(Path('config/visibility.json').read_text())
    need(policy['start']==baseline['cutoff'] and visibility['lag']==policy['lag']==7 and visibility['policy']=='snapshot','Date rule changed')
    need(json.loads(package['tariffs.json'])==config and config['temperature']==policy['temperature'],'Price or settings mismatch')
    need(approval['dates']==[policy['start'],policy['end']] and approval['model']==config['model'],'Unapproved dates or model')
    policy['model']=config['model']
    from eval.release.gate import TAG
    need(policy['seed']==42 and policy['per_stratum']==100 and policy['tag']==TAG,'Sampling drift')
    need(policy['end']==str(date.fromisoformat(policy['start'])+timedelta(days=55)),'Invalid evaluation span')
    need(config['model'] and approval['price_checked'] is True and approval['redaction_reviewed'] is True,'Rate or caption review missing')
    source=json.loads(package['source.json'])
    need(isinstance(source['sha256'],str) and isinstance(approval['archive_sha256'],str),'Source digest required')
    need(source['sha256']==approval['archive_sha256'] and source['complete_frame'] is True and source['privacy_checked'] is True and source['history_verified'] is True,'Projection attestation missing')
    need(re.fullmatch('[0-9a-f]{64}',source['sha256']) and source['split_commit']==approval['commit'] and source['frozen_roster_verified'] is True,'Frozen cohort evidence')
    need(isinstance(source['missing'],dict) and source['prefix_coverage'] and source['provenance'],'Missing source QA')
    roster=json.loads(package['roster.json'])
    from src.ingest.rules import cfg
    need(len(roster)==cfg['keep'] and all(re.fullmatch('[0-9a-f]{64}',k) for k in roster) and Counter(roster.values())==dict(seen=1350,unseen=150),'Frozen strata mismatch')
    rows=(json.loads(line) for line in package['candidates.jsonl'].splitlines())
    pairs,inventory=choose(rows,roster,policy)
    need(len(set(row['post'] for row,h in pairs))==200,'Repeated sampled key')
    need(approval['sample_sha256']==checksum(json.dumps([row['post'] for row,h in pairs],separators=(',',':')).encode()),'Pre-reviewed sample mismatch')
    need(source['projected_rows']==inventory['distinct']+inventory['duplicates'],'Candidate count mismatch')
    # Validate the campaign handoff without accepting outcome fields or creator attributes.
    brief=json.loads(package['brief.json'])
    need(type(brief)==dict and brief.get('reviewed') is True and brief.get('campaign'),'Missing reviewed campaign brief')
    del package
    audit=vault/'private.jsonl'
    with audit.open('x',encoding='utf8') as f:
        def record(kind,data):
            f.write(json.dumps(dict(kind=kind,data=data),allow_nan=False)+'\n')
            f.flush();os.fsync(f.fileno())
        record('provenance',dict(commit=approval['commit'],files=approval['files'],source=source,inventory=inventory,settings=policy))
        def send(prompt):
            from datetime import datetime,timezone
            need(datetime.now(timezone.utc)<datetime.fromisoformat(approval['expires_utc']),'Authorization expired')
            opts={k:policy[k] for k in ('temperature','maxOutputTokens','topP')}
            return generate_raw(prompt,config['timeout_seconds'],opts)
        predictions=benchmark(pairs,roster,policy,caption_model(),send,charge,record)
        output=vault/'predictions.json'
        with output.open('xb') as result:
            result.write(json.dumps(predictions,allow_nan=False).encode())
            result.flush();os.fsync(result.fileno())
        signature=checksum(output.read_bytes())
        record('complete',dict(count=len(predictions),sha256=signature))
    print('Journal complete. Prediction SHA-256',signature)
    print('Prediction receipt recorded. Sealed scoring belongs to the lead.')
if __name__=='__main__':main()
