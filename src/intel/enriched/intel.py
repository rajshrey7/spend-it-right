from src.trend.data import *
from src.intel import tmp,settings,end,cal,stop
from src.intel.fit import matrix,lgb,predict
from src.intel.features import plan_names,caption_names
from src.intel.evaluate import ci_scores
from src.intel.windows import mature,correction
from src.intel.spending import smear,predict_slots
from src.planner.planner import verify,risk_plan
import csv

def run():
    data=matrix(); ids,d,n,y=data[:,:4].T
    trend=np.load(work/'feature.npy',mmap_mode='r')
    tr=np.flatnonzero(mature(d,start,True))
    val=np.flatnonzero((d>=start)&(d<=stop)&np.isin(n,[3,10]))
    tuning=(d[val]<=end)&(n[val]==10)
    final=(d[val]>=cal)&(n[val]==10)
    summaries={}
    def train(train_rows,alpha,leaves,names,col):
        x=np.column_stack([data[train_rows,5:5+len(names)],trend[train_rows,col]]).astype('f4')
        opts=dict(objective='quantile',alpha=alpha,num_leaves=leaves,learning_rate=settings['rate'],max_bin=settings['bins'],min_data_in_leaf=settings['min_leaf'],num_threads=settings['threads'],seed=42,deterministic=True,force_col_wise=True,verbosity=-1)
        return lgb.train(opts,lgb.Dataset(x,label=y[train_rows],feature_name=names+['topic_trend_score']),num_boost_round=settings['rounds'])
    def inputs(idx,names,col):return np.column_stack([data[idx,5:5+len(names)],trend[idx,col]])
    for mode,names,col in [('plan',plan_names,0),('caption',caption_names,1)]:
        no_grid=json.loads(Path('reports/stage5/grid.json').read_text())['results']
        leaves=no_grid[mode]['chosen']
        q=[]
        for alpha in settings['alphas']:
            model=train(tr,alpha,leaves,names,col)
            q.append(predict(model,inputs(val,names,col)))
            model.save_model(str(work/f'{mode}-{alpha}.txt'))
        full=np.sort(np.column_stack(q),axis=1)
        base=np.sort(np.load(tmp/f'{mode}-{leaves}.npy'),axis=1)
        # ci_scores pairs both methods by creator; its reference key is named zero internally.
        s=ci_scores(ids[val[tuning]],y[val[tuning]],dict(zero=base[tuning],intel_full=full[tuning]))
        s['intel_no_trend']=s.pop('zero')
        s['nonzero_trend_rows']=int(np.count_nonzero(trend[val[tuning],col]))
        s['weeks']={}
        for ds,origin in zip(cfg['tuning'][:4],origins[:4]):
            mask=tuning & (d[val]>=origin) & (d[val]<origin+7)
            target=y[val[mask]]
            s['weeks'][ds]=dict(rows=len(target),intel_no_trend=np.mean(abs(target-base[mask,1])),intel_full=np.mean(abs(target-full[mask,1])))
        s['calibration']=correction(y[val[final]],full[final],True)
        if mode=='plan':
            production_leaf=leaves
            production_errors=np.column_stack([d[val[final]],data[val[final],9],y[val[final]]-full[final,1]])
        summaries[mode]=s
        print(mode,s['intel_full']['baseline_minus_mae'],flush=True)
    # Historical replays use 15 leaves and pre-June OOF residuals, matching Stage 5.
    folds=list(map(day,settings['oof']))
    residuals=[]
    production_oof=[]
    for a,b in zip(folds,folds[1:]):
        train_idx=np.flatnonzero(mature(d,a,True))
        test=np.flatnonzero((d>=a)&(d<b)&(n==10)&mature(d,start,True))
        model=train(train_idx,.5,15,plan_names,0)
        residuals.append(np.column_stack([d[test],data[test,9],y[test]-predict(model,inputs(test,plan_names,0))]))
        production_model=train(train_idx,.5,production_leaf,plan_names,0)
        production_oof.append(np.column_stack([d[test],data[test,9],y[test]-predict(production_model,inputs(test,plan_names,0))]))
    scale=smear(np.vstack(residuals),.99)
    assert scale['last_label']+lag<start
    production_scale=smear(np.vstack([*production_oof,production_errors]),.99)
    assert production_scale['last_label']==stop
    models=[train(tr,alpha,15,plan_names,0) for alpha in settings['alphas']]
    states=json.loads((tmp/'dates.json').read_text()); extra=json.loads((work/'plan_feature.json').read_text())
    dev,held=partition()
    people={r['ch']:(r['followers'],r['price']) for r in pq.read_table('data/processed/creators.parquet').to_pylist() if r['ch'] in dev}
    locked={}
    for ds,h in states.items():
        assert set(h)<=dev and not set(h)&held
        x=[h[ch]['x']+[extra[ds][ch]] for ch in sorted(h)]
        pool=predict_slots(h,np.column_stack([predict(m,x) for m in models]),scale,.10)
        for budget in (600000,1000000):
            order=risk_plan({ch:people[ch] for ch in pool},{ch:r['scores'] for ch,r in pool.items()},budget)
            verify(order,people,budget);locked[ds,budget]=order
    actual=json.loads((tmp/'labels.json').read_text())
    with Path('reports/stage5/plans.csv').open() as f:
        baseline={(r['date'],int(r['budget'])):int(r['views']) for r in csv.DictReader(f) if r['cap']=='0.99' and r['risk']=='0.1'}
    replay=[]
    for (ds,b),order in locked.items():
        full=sum(sum(actual[ds][ch][:k]) for ch,k in order.items())
        replay.append(dict(date=ds,budget=b,intel_no_trend=baseline[ds,b],intel_full=full,delta=full-baseline[ds,b]))
    report('intel.json',dict(scores=summaries,replay=replay,production_scale=production_scale,reference='Stage 5 c2b7cd4; cap .99; lambda .10',rows_checked=len(data)))
    print(replay)
if __name__=='__main__':run()
