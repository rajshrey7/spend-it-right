"""Forward-only residual generation, split choice and six final quantile fits."""
from src.intel import *
from src.intel.features import plan_names,caption_names
from src.intel.windows import mature,correction_indices
import lightgbm as lgb
import gc

def matrix():
    return np.load(tmp/'rows.npy',mmap_mode='r')[:int((tmp/'n.txt').read_text())]

def fit(x,y,alpha,leaves,names):
    if len(names)!=x.shape[1] or names not in (plan_names,caption_names):raise ValueError('Column guard')
    opts=dict(objective='quantile',alpha=alpha,num_leaves=leaves,learning_rate=settings['rate'],max_bin=settings['bins'],min_data_in_leaf=settings['min_leaf'],num_threads=settings['threads'],seed=settings['seed'],deterministic=True,force_col_wise=True,verbosity=-1)
    ds=lgb.Dataset(x,label=y,feature_name=names,params={'max_bin':opts['max_bin']})
    model=lgb.train(opts,ds,num_boost_round=settings['rounds'])
    model.free_dataset()
    return model
def predict(model,x):
    return model.predict(np.asarray(x,dtype=np.float32),num_threads=settings['threads'])

def fit_block(data,train_idx,test_idx,names,k,qs,path=None):
    if set(train_idx)&set(test_idx):raise ValueError('Fold collision')
    x=np.ascontiguousarray(data[train_idx,5:5+len(names)],dtype='f4')
    y=data[train_idx,3]
    predictions=[]
    for q in qs:
        model=fit(x,y,q,k,names)
        if path:model.save_model(str(tmp/f'{path}_{k}_{q}.txt'))
        predictions.append(predict(model,data[test_idx,5:5+len(names)]))
        del model
        gc.collect()
        print('Fit',path,k,q,len(y),len(test_idx),flush=True)
    return np.column_stack(predictions)

def run():
    data=matrix()
    ch,d,n,y=data[:,:4].T
    assert max(d)<=stop and max(n)==10 and min(n)==3
    full=n==10
    train=np.flatnonzero(mature(d,start,True))
    val=np.flatnonzero((d>=start)&(d<=stop)&((n==3)|full))
    a,b,c,s,e=map(day,settings['rehearsal'])
    choose=(d[val]<=end)&full[val]
    temp=choose&(d[val]<=a)
    folds=list(map(day,settings['oof']))
    tables={}
    for name,names in [('plan',plan_names),('caption',caption_names)]:
        measures=[]
        for leaves in settings['leaves']:
            raw=fit_block(data,train,val,names,leaves,settings['alphas'],name)
            np.save(tmp/f'{name}-{leaves}.npy',raw)
            def key(mask):
                diff=y[val[mask],None]-np.sort(raw[mask],axis=1)
                return [float(np.mean(abs(diff[:,1]))),float(np.mean(np.maximum(diff*settings['alphas'],diff*(np.array(settings['alphas'])-1)))),leaves]
            measures.append((key(choose),key(temp)))
        tables[name]=dict(grid=measures,chosen=min(v[0] for v in measures)[2],early=min(v[1] for v in measures)[2])
        print(name,tables[name],flush=True)
    save('grid.json',tables)
    # Time-blocked, non-overlapping validation labels. Each observation appears once.
    for leaves in settings['leaves']:
        oof=[]
        for first,finish in zip(folds,folds[1:]):
            tr=np.flatnonzero(mature(d,first,True))
            valid=np.flatnonzero(full&(d>=first)&(d<finish)&mature(d,start,True))
            assert max(d[tr])+lag<min(d[valid])
            preds=fit_block(data,tr,valid,plan_names,leaves,[.5])
            oof.append(np.column_stack([d[valid],data[valid,9],y[valid]-preds[:,0]]))
        np.save(tmp/f'oof-{leaves}.npy',np.vstack(oof))
    # Creator-disjoint proxy, each validation creator absent from all corresponding fits.
    ids=np.unique(ch)
    np.random.default_rng(settings['seed']).shuffle(ids)
    for name,names in [('plan',plan_names),('caption',caption_names)]:
        targets=val[d[val]<=end]
        proxy=np.full((len(targets),3),np.nan)
        for fold in np.array_split(ids,5):
            train_fold=train[~np.isin(ch[train],fold)]
            test_fold=np.isin(ch[targets],fold)
            assert not np.intersect1d(ch[train_fold],ch[targets[test_fold]]).size
            proxy[test_fold]=fit_block(data,train_fold,targets[test_fold],names,settings['leaves'][0],settings['alphas'])
        if not np.isfinite(proxy).all():raise ValueError('Incomplete cold-start proxy')
        np.save(tmp/f'proxy-{name}.npy',proxy)
    print('DONE PROVISIONAL')
if __name__=='__main__':run()
