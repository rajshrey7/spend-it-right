"""Frozen feature builders. No targets enter predictors or sampled prompts."""
from collections import defaultdict
from statistics import median
from bisect import bisect_left,bisect_right
from datetime import date,timedelta
from pathlib import Path
import json,math
from eval.release.gate import need,checksum
from eval.release.paired import sample,scrub
from src.intel import np,day,tmp,settings
from src.intel.features import features,clean,caption_names,plan_names
from src.intel.evaluate import ci_scores,baseline


def frozen():
    from src.intel.fit import lgb,predict
    from src.intel import boost
    corrections=json.loads((boost.folder/'calibration.json').read_bytes())
    text=boost.load_text()
    models={}
    for mode in ('caption','plan'):
        models[mode]=[]
        for q in settings['alphas']:
            model=lgb.Booster(model_file=str(boost.folder/f'{mode}_{q}.txt'))
            need(model.feature_name()==boost.columns(mode),'Feature order mismatch')
            models[mode].append(model)
    def infer(mode,x,size=10):
        offsets=corrections['cold' if size==3 else mode]
        q=np.sort(np.column_stack([predict(m,x) for m in models[mode]]),axis=1)
        q[:,0]-=offsets[0]
        q[:,2]+=offsets[1]
        need(np.isfinite(q).all(),'Invalid quantiles')
        return q
    for mode,size in [('caption',10),('caption',3),('plan',10)]:
        infer(mode,[np.zeros(len(boost.columns(mode)))],size)
    scout=lgb.Booster(model_file='reports/stage6/models/topic-lightgbm.txt')
    need(scout.num_feature()==11,'Scout feature mismatch')
    return dict(infer=infer,scout=scout,scale=corrections['scale'],rich=True,text=text,
                topics=json.loads(Path('splits/topics.json').read_bytes())['topics'],
                interval=json.loads(Path('splits/v2/PROVISIONAL.json').read_bytes())['interval'])


def candidates(histories,roster,policy):
    # Eligibility always uses the full visible history, including in the 3-post test.
    pools=defaultdict(list)
    for ch,rows in histories.items():
        dates=[r[0] for r in rows]
        for i in range(bisect_left(dates,date.fromisoformat(policy['start'])),len(rows)):
            d,key,*_=rows[i]
            need(str(d)<=policy['end'],'Late row')
            end=bisect_right(dates,d-timedelta(days=policy['lag']))
            if end<10:continue
            before=bisect_left(dates,d)
            meta=dict(creator=ch,post=checksum(key.encode()),date=str(d),index=i,before=before)
            pools[roster[ch]].append((meta,end))
    return pools


def prepare_sample(pools,histories,policy,review):
    result=[]
    for meta,end in sample(pools,policy):
        rows=histories[meta['creator']]
        title=rows[meta['index']][3]
        redacted=review(meta['post'],title)
        need(scrub(redacted)==redacted,'Caption needs redaction')
        history=[dict(visible_views=x[2]) for x in rows[end-10:end]]
        result.append((dict(meta,caption=redacted),history))
    need(len(result)==len({r['post'] for r,h in result})==200,'Sample collision')
    return result


def score(pools,histories,models):
    report={}
    cases={}
    for group,items in pools.items():
        from src.intel import boost
        all_x=[];short_x=[];creators=[];targets=[]
        documents=[];past=[];cold_past=[]
        for meta,end in items:
            ch=meta['creator']
            rows=histories[ch]
            i=meta['index'];before=meta['before']
            d,key,v,title,*_=rows[i]
            def pack(row):return day(str(row[0])),row[1],row[2],clean(row[3])
            visible=list(map(pack,rows[end-10:end]))
            prior=list(map(pack,rows[max(0,before-56):before]))
            x=features(visible,prior,day(str(d)),title)
            x[9:12]=[before-bisect_left(rows,d-timedelta(days=w),key=lambda r:r[0]) for w in (7,28,56)]
            if models.get('rich'):
                # Current text is available only for post scoring, never for planning.
                documents.append(title+' '+(rows[i][4] or ''))
                past.append(' '.join(r[3] for r in rows[end-10:end]))
                x.extend(boost.history(list(map(pack,rows[max(0,end-20):end])),day(str(d))))
            all_x.append(x)
            if group=='unseen':
                short=features(visible[-3:],visible[-3:],day(str(d)),title)
                if models.get('rich'):
                    cold_past.append(' '.join(r[3] for r in rows[end-3:end]))
                    short.extend(boost.history(visible[-3:],day(str(d))))
                short_x.append(short)
            creators.append(ch)
            usual=median(r[2] for r in visible)
            targets.append(math.log((v+1)/(usual+1)))
        if models.get('rich'):
            all_x=np.column_stack([all_x,boost.encode(*models['text'],documents,past)])
            if short_x:
                short_x=np.column_stack([short_x,boost.encode(*models['text'],documents,cold_past)]).tolist()
        q=(models['caption18'].score(items,histories,all_x) if 'caption18' in models
           else models['infer']('caption',all_x))
        methods=dict(zero=baseline(models['interval'],len(items)),caption=q)
        if short_x:methods['three']=models['infer']('caption',short_x,3)
        report[group]=ci_scores(creators,np.array(targets),methods)
        if short_x:
            report[group]['three_minus_full']=ci_scores(creators,np.array(targets),
                dict(zero=methods['three'],full=q))['full']
        for (meta,_),quantiles in zip(items,q):
            cases[meta['post']]=(quantiles.tolist(),histories[meta['creator']][meta['index']][2])
    return report,cases
