"""Calibrate the three-post diagnostic separately and score held-forward July rows."""
from itertools import groupby
import json
from pathlib import Path
from src.intel import boost, np, start, end, cal, stop, day, lag, settings, tmp
from src.intel.windows import correction, widen
from src.intel.fit import matrix, lgb, predict
from src.intel.evaluate import ci_scores, baseline
from src.planner.snapshot import development, stream


def cold():
    ids,_=development()
    documents,previous,extra,targets=[],[],[],[]
    for _,g in groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0]):
        rows=sorted((day(d),key,v,t,t+' '+(tags or '')) for _,d,key,v,t,tags in g)
        days=np.array([r[0] for r in rows])
        for d,key,v,t,doc in rows[days.searchsorted(cal):days.searchsorted(stop,'right')]:
            j=days.searchsorted(d-lag,'right')
            if j<10:
                continue
            short=rows[j-3:j]
            documents.append(doc)
            previous.append(' '.join(r[3] for r in short))
            extra.append(boost.history(short,d))
            targets.append(np.log((v+1)/(np.median([r[2] for r in rows[j-10:j]])+1)))
    records=matrix()[1::2]
    ref=records[(records[:,1]>=cal)&(records[:,1]<=stop)]
    np.testing.assert_allclose(targets,ref[:,3],atol=1e-12)
    assert (ref[:,2]==3).all()
    x=np.column_stack([ref[:,5:],extra,boost.encode(*boost.load_text(),documents,previous)])
    q=np.sort(np.column_stack([predict(lgb.Booster(model_file=str(boost.folder/f'caption_{a}.txt')),x)
                                for a in settings['alphas']]),axis=1)
    return correction(ref[:,3],q)


def evaluate():
    data=matrix()
    use=(data[:,1]>=start)&(data[:,1]<=stop)&(data[:,2]==10)
    creators,dates,_,y=data[use,:4].T
    tuning=dates<=end
    early=(dates>=day('2019-06-20'))&(dates<=day('2019-06-24'))
    july=(dates>=day('2019-07-01'))&tuning
    assert dates[early].max()+lag<=dates[july].min() and dates[july].max()<cal
    interval=json.loads(Path('splits/v2/PROVISIONAL.json').read_bytes())['interval']
    report=dict(status='PROVISIONAL',prefix_pct=16.715,training_rows=int(((data[:,2]==10)&
                (data[:,1]+lag<start)).sum()),calibration_rows=int((dates>=cal).sum()))
    for mode in ('caption','plan'):
        old=np.sort(np.load(tmp/f'{mode}-31.npy')[data[(data[:,1]>=start)&(data[:,1]<=stop),2]==10],axis=1)
        new=np.load(boost.folder/f'{mode}.npy')
        report[mode]={}
        for name,mask in [('tuning',tuning),('forward',july)]:
            def calibrated(q):
                if name=='tuning':
                    return q[mask]
                return widen(q[mask],correction(y[early],q[early]))
            before,after=calibrated(old),calibrated(new)
            scores=ci_scores(creators[mask],y[mask],dict(zero=baseline(interval,mask.sum()),old=before,new=after))
            scores['old_minus_new']=ci_scores(creators[mask],y[mask],dict(zero=before,new=after))['new']['baseline_minus_mae']
            report[mode][name]=scores
            print(mode,name,scores['new']['mae'],scores['new']['coverage'],scores['new']['width'],scores['old_minus_new'])
    path=Path('reports/stage9')
    path.mkdir(exist_ok=True)
    (path/'intel.json').write_text(json.dumps(report,indent=2,default=lambda x:x.item()),newline='\n')


if __name__=='__main__':
    evaluate()
    path=boost.folder/'calibration.json'
    production=json.loads(path.read_bytes())
    production['cold']=cold()
    path.write_text(json.dumps(production,indent=2,default=lambda x:x.item()))
