"""Fit the selected 18A specification on the original nested development cohort."""
import json
from eval.intel18_base import OUT, sample, vectorizer, development, train_documents, np, verify
from eval.ensemble17 import lgb, correction
from eval.reproduce import sha

DEST=OUT/'selected'


def run():
    rows,(train,tune,fit,check,proxy),held=sample()
    DEST.mkdir(exist_ok=True)
    verify(OUT/'base.npy','3008392e75ca10267cad3603bcb63784f6899df8194656726ae492e58b40d93e')
    verify(OUT/'retrieval.npy','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f')
    x=np.column_stack([np.load(OUT/(name+'.npy'),mmap_mode='r') for name in ('base','retrieval')])
    y=rows[:,3]
    ds=lgb.Dataset(x[train],label=y[train])
    opts=dict(objective='quantile',num_leaves=56,min_data_in_leaf=120,
              learning_rate=.055,seed=42,deterministic=True,force_col_wise=True,
              num_threads=3,verbosity=-1)
    preds=[]
    for label,alpha in zip(('low','mid','high','absolute'),(.1,.5,.9,None)):
        params=dict(opts,alpha=alpha) if alpha else dict(opts,objective='regression_l1',
                    num_leaves=40,min_data_in_leaf=160,learning_rate=.045,feature_fraction=.78)
        model=lgb.train(params,ds if alpha else lgb.Dataset(x[train],label=y[train]),120 if alpha else 210)
        model.save_model(str(DEST/(label+'.txt')))
        preds.append(model.predict(x[tune],num_threads=3))
        print(label,flush=True)
    q=np.sort(np.column_stack(preds[:3]),axis=1)
    q[:,1]=np.clip((q[:,1]+preds[3])/2,q[:,0],q[:,2])
    np.testing.assert_allclose(q,np.load(OUT/'blend.npy'),atol=1e-9)
    delta=correction(y[tune][fit],q[fit])
    model=vectorizer()
    from sklearn.decomposition import TruncatedSVD
    words=model.fit_transform(train_documents(development()[0],held))
    assert words.shape[0]==train.sum()
    basis=TruncatedSVD(24,random_state=42,n_iter=3).fit(words).components_
    (DEST/'vocabulary.json').write_text(json.dumps(model.vocabulary_,default=int),encoding='utf8')
    np.savez(DEST/'text.npz',idf=model.idf_,basis=basis)
    manifest=dict(model='18A',columns=x.shape[1],correction=delta,
                  files={p.name:sha(p) for p in DEST.iterdir() if p.suffix in ('.txt','.npz') or p.name=='vocabulary.json'})
    (DEST/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print('18A parity',len(q),delta)


if __name__=='__main__':
    run()
