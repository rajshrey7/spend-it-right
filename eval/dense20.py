"""Time-censored offline title vectors, local retrieval and cross-creator transfer."""
from itertools import groupby
from eval.context20 import ROOT, development, day, stream, lag
from eval.intel20 import sample, np, folds, start, end
from src.intel.boost import vectorizer

OUT = ROOT / 'intel_v2'
EMBED_FROM = -600  # Fixed early vocabulary. Hide SVD features before this date.


def titles(rows, keys=None):
    channels, _ = development()
    result = []
    for owner, (ch, group) in enumerate(groupby(stream(channels, ['ch','d','id','title']), lambda r:r[0])):
        posts = sorted((day(d), key, title) for _,d,key,title in group if d <= '2019-07-07')
        days = np.array([p[0] for p in posts])
        ix = np.flatnonzero(days.searchsorted(days-lag, side='right') >= 10)
        sample_rows = rows[len(result):len(result)+len(ix)]
        if channels[ch] != f'C{owner+1:04d}' or not np.all(sample_rows[:,0] == owner):
            raise ValueError('Creator alignment')
        np.testing.assert_array_equal(sample_rows[:,1], days[ix])
        if keys is not None:
            keys.extend(posts[j][1] for j in ix)
        result.extend(posts[j][2] for j in ix)
    if len(result) != len(rows):
        raise ValueError('Incomplete title join')
    return result


def panels(rows, masks, held):
    train, tune, cal, check, proxy = masks
    ids, days = rows[:,:2].T
    if lag != 7 or days.max() > end or days[train].max()+lag >= start:
        raise ValueError('Development dates')
    for name, (a,c,b) in zip('ABC', folds(held)):
        tr = train & np.isin(ids,a)
        ev = tune & np.isin(ids,np.r_[c,b])
        test = np.isin(ids[ev],b)
        fit = cal[ev[tune]] & ~test
        if set(ids[tr]) & set(ids[ev]) or set(ids[ev][fit]) & set(ids[ev][test]):
            raise ValueError('Panel overlap')
        yield name,tr,ev,fit,check[ev[tune]],test
    if set(ids[train]) & set(ids[tune][proxy]) or (cal & proxy).any():
        raise ValueError('Proxy overlap')
    yield 'primary',train,tune,cal,check,proxy


def top_stats(sim, values, count):
    k = min(count,sim.shape[1])
    ix = np.argpartition(-sim,k-1,axis=1)[:,:k]
    scores = np.take_along_axis(sim,ix,axis=1)
    good = np.isfinite(scores)
    z = np.where(good,np.take_along_axis(values,ix,axis=1),np.nan)
    out = np.full((len(sim),4),np.nan,dtype='f4')
    has = good.any(axis=1)
    if has.any():
        valid = z[has]
        out[has] = np.column_stack([np.nanmean(valid,1),np.nanmedian(valid,1),
                                    np.nanstd(valid,1),scores[has].max(1)])
    return out


def local_vectors(vec, dates, y):
    result = np.full((len(y),8),np.nan,dtype='f4')
    for off in range(0,len(y),128):
        ix = np.arange(off,min(off+128,len(y)))
        bounds = dates.searchsorted(dates[ix]-lag,side='right')
        if not bounds.max():
            continue
        sim = vec[ix] @ vec[:bounds.max()].T
        sim[np.arange(sim.shape[1]) >= bounds[:,None]] = -np.inf
        sim[sim<=0] = -np.inf
        values = np.broadcast_to(y[:bounds.max()],sim.shape)
        result[ix] = np.column_stack([top_stats(sim,values,k) for k in (3,10)])
    result[dates<EMBED_FROM] = np.nan
    return result


def neighbors(vec, donors, queries, ids, days, target):
    # Two fixed random-hyperplane tables shortlist up to 192 mature posts.
    # Time ordering is enforced before shortlisting. Rerank by exact cosine.
    rng = np.random.default_rng(42)
    hashes = []
    for _ in range(2):
        planes = rng.normal(size=(vec.shape[1],10)).astype('f4')
        codes = (vec@planes>0).astype('i4') @ (1<<np.arange(10))
        order = donors[np.lexsort((donors,days[donors],codes[donors]))]
        key = codes*10000 + days.astype('i8')
        ends = np.searchsorted(key[order],key[queries]-lag,side='right')
        hashes.append((codes,order,ends))
    result = np.full((len(queries),4),np.nan,dtype='f4')
    for off in range(0,len(queries),1024):
        ix = queries[off:off+1024]
        blocks = []
        for codes,order,ends in hashes:
            idx = ends[off:off+len(ix),None]-np.arange(1,97)
            j = order[idx.clip(min=0)]
            good = (idx>=0)&(codes[j]==codes[ix,None])&(ids[j]!=ids[ix,None])
            blocks.append(np.where(good,j,-1))
        j = np.sort(np.column_stack(blocks),axis=1)
        keep = (j>=0)&(np.diff(j,axis=1,prepend=-1)!=0)
        if np.any(keep & (days[j]+lag>days[ix,None])):
            raise ValueError('Immature neighbor')
        sim = np.einsum('ij,ikj->ik',vec[ix],vec[j])
        sim[~keep | (sim<=0)] = -np.inf
        result[off:off+len(ix)] = top_stats(sim,target[j],10)
    return result


def creator_groups(owners, tr):
    indices = np.random.default_rng(42).permutation(np.unique(owners[tr]))
    group = np.full(int(owners.max())+1,-1)
    group[indices.astype(int)] = np.arange(len(indices))%4
    return group


def ridge_oof(matrix, tr, ev, owners, days, y):
    from sklearn.linear_model import Ridge
    fold = creator_groups(owners, tr)[owners.astype(int)]
    out = np.full(len(tr), np.nan,dtype='f4')
    for boundary in range(EMBED_FROM,start,120):
        selected = tr & (days>=boundary) & (days<boundary+120)
        past = tr & (days+lag<=boundary)
        for k in range(4):
            val = selected & (fold==k)
            fit = past & (fold!=k)
            if val.any():
                out[val] = Ridge(alpha=12,solver='lsqr',max_iter=15,tol=.001).fit(
                    matrix[fit],y[fit]).predict(matrix[val])
    # Each evaluated creator, including a seen creator, gets a model excluding its fold.
    for k in range(-1,4):
        val = ev & (fold==k)
        fit = tr & (fold!=k)
        if val.any():
            out[val] = Ridge(alpha=12,solver='lsqr',max_iter=15,tol=.001).fit(
                matrix[fit],y[fit]).predict(matrix[val])
    return out


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    rows,masks,held = sample()
    ids,days,_,y = rows[:,:4].T
    vectorizer()
    from sklearn.feature_extraction.text import HashingVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import normalize
    from scipy.sparse import hstack, csr_matrix
    hashed = HashingVectorizer(ngram_range=(1,2),n_features=32768,dtype=np.float32,
                               alternate_sign=True).transform(titles(rows))
    print('Aligned',hashed.shape,flush=True)
    for name,tr,ev,*_ in panels(rows,masks,held):
        early = tr & (days+lag<=EMBED_FROM)
        basis = TruncatedSVD(48,n_iter=4,random_state=42).fit(hashed[early])
        vec = normalize(basis.transform(hashed))
        active = np.isin(ids,np.unique(ids[tr|ev]))
        result = np.full((len(rows),13),np.nan,dtype='f4')
        bounds = ids.searchsorted(np.arange(1351))
        for a,b in zip(bounds,bounds[1:]):
            if b>a and active[a]:
                result[a:b,:8] = local_vectors(vec[a:b],days[a:b],y[a:b])
        q = np.flatnonzero((tr|ev)&(days>=EMBED_FROM))
        result[q,8:12] = neighbors(vec,np.flatnonzero(tr),q,ids,days,y)
        print(name,'retrieval',len(q),flush=True)
        result[:,12] = ridge_oof(hstack([hashed,csr_matrix(.35*vec)],format='csr'),tr,ev,ids,days,y)
        np.save(OUT/(name+'.npy'),result)
        print(name,'ready',flush=True)


if __name__=='__main__':
    run()
