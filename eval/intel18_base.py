"""Rebuild Stage 17C with development-only unseen creators and no shared text fit."""
from random import Random
from eval.dev_diagnostics17 import (locked_rows, prepare_text, development, train_documents,
                                    nested, vectorizer, design, quantiles, folder, np, end, WORK)
from src.planner.integrity import verify

OUT = WORK.parent/'research18'


def sample():
    verify(folder/'history.npy','7296750715eecd2f9064e6c2d2ce79210b506258cc114a9e8286c2a9f609cd10')
    full = locked_rows()
    keep = full[:,1]<=end
    rows = full[keep]
    withheld = set(Random(42).sample(range(1350),135))
    masks = nested(rows[:,1],rows[:,0],list(withheld))
    train,tune,fit,check,unseen = masks
    if (train.sum(),tune.sum(),fit.sum(),check.sum(),unseen.sum())!=(489601,14684,6788,3553,1361):
        raise ValueError('Development split mismatch')
    return rows,masks,withheld


def rebuild():
    OUT.mkdir(parents=True,exist_ok=True)
    rows,masks,held = sample()
    train,tune,_,_,unseen = masks
    for part in (~unseen,unseen):
        usual = abs(rows[tune,3][part]).mean()
        print('Usual MAE / goal',usual,.8*usual,flush=True)
    ids,_ = development()
    model = vectorizer()
    from sklearn.decomposition import TruncatedSVD
    words = model.fit_transform(train_documents(ids,held))
    assert len(ids)==1350 and words.shape[0]==train.sum()
    basis = TruncatedSVD(24,random_state=42,n_iter=3).fit(words).components_
    del words
    print('Nested text fit complete',flush=True)
    text = prepare_text(rows,(model,basis))
    full = locked_rows()
    x = design(rows,np.load(folder/'history.npy',mmap_mode='r')[full[:,1]<=end],text,'caption')
    np.save(OUT/'base.npy',x.astype('f4'))
    q = quantiles(x,rows[:,3],train,tune,56)
    np.testing.assert_allclose([abs(q[p,1]-rows[tune,3][p]).mean() for p in (~unseen,unseen)],
                               [.6618922015998425,.6763632370530965],rtol=1e-7)
    np.save(OUT/'reference.npy',q)
    print('Reference MAE matched',flush=True)


if __name__=='__main__':
    rebuild()
