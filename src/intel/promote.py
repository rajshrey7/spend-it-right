"""Fit the approved 9A models. All outputs are separate from Stage 5."""
from itertools import groupby
import json
from src.intel import start, end, stop, cal, day, lag, np, settings, tmp
from src.intel.fit import matrix, lgb, predict
from src.intel.windows import mature, correction, widen
from src.intel.spending import smear
from src.intel.boost import folder, richer, vectorizer, encode, columns, load_text
from src.planner.snapshot import development, stream
from eval.reproduce import sha


def build(rows):
    ids, _ = development()
    docs, past = [], []
    extra = np.empty((len(rows), 11))
    offset = 0
    for ch, group in groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0]):
        posts = sorted((day(d),key,v,t,t+' '+(tags or '')) for _,d,key,v,t,tags in group)
        days = np.array([p[0] for p in posts])
        views = np.array([p[2] for p in posts])
        bounds = days.searchsorted(days-lag,'right')
        valid = np.flatnonzero((bounds>=10)&(days<=stop))
        if not len(valid):
            continue
        # Verify the complete post alignment before borrowing Stage 5 feature columns.
        part = rows[offset:offset+len(valid)]
        np.testing.assert_array_equal(part[:,1],days[valid])
        np.testing.assert_allclose(part[:,3],np.log((views[valid]+1)/(part[:,4]+1)),atol=1e-12)
        counts = np.minimum(bounds[valid],20)
        for n in np.unique(counts):
            which = np.flatnonzero(counts==n)
            i = valid[which]
            index = bounds[i,None] - np.arange(n,0,-1)
            assert np.all(days[index[:,-1]]+lag<=days[i])
            extra[offset+which] = richer(days[index],views[index],days[i])
        for i in valid:
            docs.append(posts[i][4])
            past.append(' '.join(r[3] for r in posts[bounds[i]-10:bounds[i]]))
        offset += len(valid)
    assert offset == len(rows)
    np.save(folder/'history.npy', extra)
    print('Aligned histories',len(rows),flush=True)
    model = vectorizer()
    from sklearn.decomposition import TruncatedSVD
    train = mature(rows[:,1],start,True)
    x = model.fit_transform(doc for doc, keep in zip(docs,train) if keep)
    print('Training text', x.shape,flush=True)
    sv = TruncatedSVD(24, random_state=42, n_iter=3).fit(x)
    del x
    (folder/'vocabulary.json').write_text(json.dumps({k:int(v) for k,v in model.vocabulary_.items()}))
    np.savez(folder/'text.npz', idf=model.idf_, components=sv.components_)
    restored, components = load_text()
    text = np.empty((offset,25),dtype='f4')
    for i in range(0,offset,4096):
        block = slice(i,i+4096)
        text[block] = encode(model,sv.components_,docs[block],past[block])
        if i == 0:
            np.testing.assert_allclose(text[block],encode(restored,components,docs[block],past[block]),atol=1e-6)
    np.save(folder/'text_features.npy',text)


def fit(x, y, mode, alpha):
    params = dict(objective='quantile', alpha=alpha, num_leaves=28, min_data_in_leaf=80,
                  learning_rate=.055, num_threads=3, verbosity=-1, seed=42,
                  deterministic=True, force_col_wise=True)
    return lgb.train(params,lgb.Dataset(x,label=y,feature_name=columns(mode)),120)


def train(rows):
    d,y=rows[:,1],rows[:,3]
    training=mature(d,start,True)
    assert d[training].max()==day('2019-06-02') and d.max()==day('2019-07-28')
    valid=d>=start
    print('Train, tuning, calibration',training.sum(),(valid&(d<=end)).sum(),(d>=cal).sum())
    extra=np.load(folder/'history.npy')
    corrections={}
    for mode, size in [('plan',16),('caption',23)]:
        x=np.column_stack([rows[:,5:5+size],extra])
        if mode=='caption':
            x=np.column_stack([x,np.load(folder/'text_features.npy')])
        predictions=[]
        for q in settings['alphas']:
            m=fit(x[training],y[training],mode,q)
            path=folder/f'{mode}_{q}.txt'
            m.save_model(str(path))
            predictions.append(predict(lgb.Booster(model_file=str(path)),x[valid]))
            print(mode,q,flush=True)
        raw=np.sort(np.column_stack(predictions),axis=1)
        np.save(folder/f'{mode}.npy',raw)
        reference=d[valid]>=cal
        corrections[mode]=correction(y[valid][reference],raw[reference])
        if mode=='plan':
            folds=list(map(day,settings['oof']))
            errors=[]
            for first,last in zip(folds,folds[1:]):
                tr=mature(d,first,True)
                val=(d>=first)&(d<last)&training
                assert d[tr].max()+lag<d[val].min()
                pred=predict(fit(x[tr],y[tr],mode,.5),x[val])
                errors.append(np.column_stack([d[val],rows[val,9],y[val]-pred]))
            oof=np.vstack(errors)
            np.save(folder/'oof.npy',oof)
            corrections['scale']=smear(oof,.99)
    (folder/'calibration.json').write_text(json.dumps(corrections,indent=2,default=lambda v:v.item()))


if __name__=='__main__':
    # Only require the signed-off source bundle when rebuilding from scratch.
    # Never replace promoted weights through a normal replay command.
    from pathlib import Path
    lock=json.loads(Path('config/development.lock.json').read_bytes())
    for key in ['rows.npy','n.txt']:
        path=tmp/key
        if sha(path)!=lock['private'][path.as_posix()]:
            raise ValueError('Stage 5 training matrix changed')
    if (folder/'calibration.json').exists():
        raise FileExistsError('Use a separate development build directory for a new fit')
    folder.mkdir(exist_ok=True)
    rows=matrix()[::2]
    assert np.all(rows[:,2]==10)
    build(rows)
    train(rows)
