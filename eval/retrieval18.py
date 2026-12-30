"""Creator-local retrieval for Caption mode. No shared vocabulary or fitted IDF."""
import re
from itertools import groupby
from eval.intel18_base import OUT, sample, development, np
from eval.channel_history import day, lag, stream, end
from scipy.sparse import csr_matrix


def tokens(text):
    words = re.findall(r'[^\W\d_]+|\d+', text.casefold())
    words = ['#' if w.isdecimal() else w for w in words]
    return set(words).union(zip(words, words[1:]))


def binary(docs):
    # Indices only identify tokens. Weights depend on the document itself.
    vocab, idx, ptr = {}, [], [0]
    for doc in docs:
        idx.extend(vocab.setdefault(w, len(vocab)) for w in doc)
        ptr.append(len(idx))
    lens = np.diff(ptr)
    vals = np.repeat(1 / np.sqrt(np.maximum(lens, 1)), lens)
    return csr_matrix((vals, idx, ptr), shape=(len(docs), len(vocab)))


def retrieve(matrix, days, views, which, bounds, usual):
    logs = np.log1p(views)
    residual = np.zeros(len(days))
    residual[which] = logs[which] - np.log1p(usual)
    chunks = []
    for i in range(0, len(which), 128):
        query = which[i:i+128]
        b = bounds[query]
        # Clamp the eligible pool individually even when queries share a batch.
        offsets = np.arange(1, min(201, b.max()+1))
        keys = b[:, None] - offsets
        valid = keys >= 0
        keys = np.maximum(keys, 0)
        low = keys.min()
        sim = (matrix[query] @ matrix[low:b.max()].T).toarray()
        ix = np.arange(len(query))[:, None]
        sim = np.where(valid, sim[ix, keys-low], -1.)
        z = logs[keys] - np.log1p(usual[i:i+128,None])
        top = np.argsort(-sim, axis=1, kind='stable')[:, :5]
        near = z[ix, top]
        s = sim[ix, top]
        age = days[query] - days[keys[ix, top[:, :1]].ravel()]
        cols = [s[:,0], s[:,4], age, near[:,0], np.median(near[:,:3],1),
                np.median(near,1), near.std(1), (sim >= .6).sum(1)]
        for power, decay in [(4, .025), (12, .004)]:
            w = np.maximum(sim, 0)**power * np.exp(-decay*offsets)
            mass = w.sum(1)
            w /= (mass[:,None]+1e-8)
            center = (w*z).sum(1)
            cols += [mass, center, (w*residual[keys]).sum(1),
                     (w*abs(z-center[:,None])).sum(1)]
        chunks.append(np.column_stack(cols))
    return np.vstack(chunks)


def history(days, views, titles, tags):
    if np.any(np.diff(days)<0) or np.any(days>end) or lag!=7:
        raise ValueError('Chronology')
    return local_history(days,views,titles,tags)


def local_history(days,views,titles,tags):
    # Caller supplies one chronological channel. Only mature matches enter retrieval.
    if np.any(np.diff(days)<0) or lag!=7:
        raise ValueError('Chronology')
    bounds = days.searchsorted(days-lag, side='right')
    which = np.flatnonzero(bounds>=10)
    if not len(which):
        return None
    usual = np.median(views[bounds[which,None]-np.arange(1,11)],1)
    docs = [tokens(t) for t in titles]
    metadata = [tokens(t or '') for t in tags]
    lengths = np.array([len(t) for t in titles])
    style = np.array([[len(d),len(m),len(d&m),sum(c.isupper() for c in t),
                       sum(c.isdigit() for c in t),t.count('!'),t.count('?'),
                       len(t),days[i]%7] for i,(d,m,t) in enumerate(zip(docs,metadata,titles))])
    prior = bounds[which,None]-np.arange(1,11)
    features = [style[which],lengths[which]-np.median(lengths[prior],1)]
    for field in (docs,metadata):
        features.append(retrieve(binary(field),days,views,which,bounds,usual))
    return which,usual,np.column_stack(features).astype('f4')


def build():
    rows,_,_ = sample()
    ids,_ = development()
    groups = groupby(stream(ids,['ch','d','id','views','title','tags']),lambda r:r[0])
    pieces = []
    offset = 0
    for ix,(ch,group) in enumerate(groups):
        posts = sorted((day(d),uid,v,t,m) for _,d,uid,v,t,m in group if d<='2019-07-07')
        if len(posts)<=10:
            continue
        dates,_,v,t,m = zip(*posts)
        days,views = np.array(dates),np.array(v,dtype=float)
        block = history(days,views,t,m)
        if block is None:
            continue
        which,usual,x = block
        part = rows[offset:offset+len(which)]
        if ids[ch]!=f'C{ix+1:04d}' or not np.all(part[:,0]==ix):
            raise ValueError('Channel alignment')
        np.testing.assert_array_equal(part[:,1],days[which])
        np.testing.assert_allclose(part[:,4],usual)
        np.testing.assert_allclose(part[:,3],np.log((views[which]+1)/(usual+1)),atol=1e-12)
        pieces.append(x)
        offset += len(which)
        if ix%250==0:
            print(ix,offset,flush=True)
    if offset!=len(rows):
        raise ValueError('Incomplete features')
    OUT.mkdir(exist_ok=True,parents=True)
    np.save(OUT/'retrieval.npy',np.vstack(pieces))


if __name__=='__main__':
    build()
