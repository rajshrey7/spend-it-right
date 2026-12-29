"""Nested creator holdout. Never reads the release roster or its scores."""
from itertools import groupby
from random import Random
import json
from eval.channel_history import locked_rows, prepare_text, WORK, development, stream
from eval.ensemble17 import masks, design, quantiles, folder, np, end, day, lag, correction, widen
from src.intel.boost import vectorizer


def nested(days, creator, withheld):
    train, tune, fit, check = masks(days)
    unseen = np.isin(creator, withheld)
    return train & ~unseen, tune, fit & ~unseen[tune], check, unseen[tune]


def train_documents(ids, withheld):
    groups = groupby(stream(ids,["ch","d","id","title","tags"]),lambda r:r[0])
    for ix,(ch,group) in enumerate(groups):
        if ix in withheld:
            continue
        if ids[ch]!=f"C{ix+1:04d}":
            raise ValueError("Creator order changed")
        posts = sorted((day(d),key,title+" "+(tags or "")) for _,d,key,title,tags in group
                       if d<="2019-06-02")
        if len(posts)>=10:
            for d,_,doc in posts:
                if d>=posts[9][0]+lag:
                    yield doc


def run():
    ids,_ = development()
    withheld = set(Random(42).sample(range(len(ids)),135))
    full = locked_rows()
    keep = full[:,1]<=end
    rows = full[keep]
    train,tune,fit,check,unseen = nested(rows[:,1],rows[:,0],list(withheld))
    model = vectorizer()
    from sklearn.decomposition import TruncatedSVD
    words = model.fit_transform(train_documents(ids,withheld))
    if words.shape[0]!=train.sum():
        raise ValueError("Training document alignment")
    basis = TruncatedSVD(24,random_state=42,n_iter=3).fit(words).components_
    del words
    print("Train and calibration",train.sum(),fit.sum(),flush=True)
    text = prepare_text(full,(model,basis))
    x = design(rows,np.load(folder/"history.npy",mmap_mode="r")[keep],text,"caption")
    pred = quantiles(x,rows[:,3],train,tune,56)
    y = rows[tune,3]
    lo,mid,hi = widen(pred,correction(y[fit],pred[fit])).T
    result = {}
    for label,part in (("seen",~unseen),("proxy_unseen",unseen)):
        valid = part & check
        result[label] = dict(posts=int(part.sum()),creators=len(np.unique(rows[tune,0][part])),
            mae=float(abs(mid[part]-y[part]).mean()),july_posts=int(valid.sum()),
            july_mae=float(abs(mid[valid]-y[valid]).mean()),
            coverage=float(((lo<=y)&(y<=hi))[valid].mean()),width=float((hi-lo)[valid].mean()))
    print(result)
    WORK.mkdir(exist_ok=True)
    (WORK/"nested.json").write_text(json.dumps(result,indent=2))


if __name__=="__main__":
    run()
