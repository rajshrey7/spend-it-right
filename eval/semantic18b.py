"""Forward, creator-grouped text transfer. All data come from verified development posts."""
from itertools import groupby
import re, json
from eval.intel18_base import sample, OUT, development, np, vectorizer
from eval.channel_history import stream, day, end
from src.intel.features import clean

ROOT = OUT/'b'
ROOT.mkdir(exist_ok=True)
FLAGS = [re.compile(r'\b'+x+r'\b',re.I) for x in
         ('review','trailer','gameplay','live','update','giveaway')]


def documents(ids,stop):
    if stop>day('2019-07-28'):
        raise ValueError('Development boundary')
    for ix,(ch,g) in enumerate(groupby(stream(ids,['ch','d','id','views','title','tags','cat']),lambda r:r[0])):
        if ids[ch]!=f'C{ix+1:04d}':
            raise ValueError('Order')
        posts=sorted((day(d),key,v,t,m,c) for _,d,key,v,t,m,c in g if day(d)<=stop)
        yield ix,posts


def aligned(rows):
    titles,tags=[],[]
    for i,posts in documents(development()[0],end):
        if len(posts)<11:
            continue
        for d,_,v,t,m,_ in posts:
            if d>=posts[9][0]+7:
                r=rows[len(titles)]
                if r[0]!=i or r[1]!=d or abs(np.log((1+v)/(1+r[4]))-r[3])>1e-8:
                    raise ValueError('Document alignment')
                titles.append(t)
                tags.append(m or '')
    if len(titles)!=len(rows):
        raise ValueError('Missing documents')
    return titles,tags


def tag_count(raw):
    tags=json.loads(raw or 'null') or []
    if isinstance(tags,str):
        tags=tags.split(',')
    return sum(bool(t.strip()) for t in tags if isinstance(t,str))


def structure(t,m):
    episode=re.search(r'(?:\b(?:episode|part|ep|pt)\.?\s*|#)(\d{1,5})\b',t,re.I)
    return [int(episode[1]) if episode else 0,*[bool(p.search(t)) for p in FLAGS],
            len(t),sum(c.isupper() for c in t)/max(len(t),1),len(re.findall(r'[^\w\s]',t)),
            len(re.findall(r'\w+',m)),tag_count(m)]


def splits(rows,train,tune,fold):
    # One historical index per time block. No query's creator can be a donor.
    dates=rows[:,1]
    group=fold[rows[:,0].astype(int)]
    for lo,hi in zip([-1000,-600,-360,-120,60,day('2019-06-10')],
                     [-600,-360,-120,60,day('2019-06-10'),end+1]):
        for f in range(3):
            q=np.flatnonzero((train|tune)&(group==f)&(dates>=lo)&(dates<hi))
            if not len(q):
                continue
            donors=np.flatnonzero(train & (group!=f) & (dates<=dates[q].min()-7))
            if len(donors)>45000:
                donors=np.sort(np.random.default_rng(42).choice(donors,45000,replace=False))
            if np.intersect1d(rows[donors,0],rows[q,0]).size:
                raise ValueError('Creator overlap')
            yield donors,q


def neighbors(a,b,y):
    # Exact top five positive cosine matches within the bounded donor bank.
    vectorizer()  # Activate the project's local scikit-learn overlay for standalone use.
    from sklearn.preprocessing import normalize
    use=np.asarray(a.getnnz(axis=0))<=max(20,.012*a.shape[0])
    bank=normalize(a[:,use]).T.tocsr()
    if not bank.shape[0]:
        return np.zeros((b.shape[0],4))
    query=normalize(b[:,use])
    result=np.zeros((b.shape[0],4))
    for start in range(0,b.shape[0],512):
        sim=query[start:start+512] @ bank
        for i in np.flatnonzero(np.diff(sim.indptr)):
            sl=slice(*sim.indptr[i:i+2])
            vals=sim.data[sl]
            top=np.argpartition(-vals,min(4,len(vals)-1))[:5]
            scores=vals[top]
            target=y[sim.indices[sl][top]]
            result[start+i]=scores.max(),scores.mean(),np.median(target),np.average(target,weights=scores)
    return result


def run():
    rows,(train,tune,*_),_=sample()
    titles,tags=aligned(rows)
    vectorizer()
    from sklearn.feature_extraction.text import HashingVectorizer,TfidfTransformer
    from sklearn.linear_model import Ridge
    from scipy.sparse import hstack
    fold=np.random.default_rng(1802).permutation(1350)%3
    parts=list(splits(rows,train,tune,fold))
    features=np.zeros((len(rows),7),dtype='f4')
    style=np.array([structure(t,m) for t,m in zip(titles,tags)],dtype='f4')
    # Feature hashing is stateless. Fit IDF and Ridge separately inside every block.
    def hashed(docs,kind,grams):
        return HashingVectorizer(n_features=2**18,ngram_range=grams,analyzer=kind,
            norm=None,alternate_sign=False,dtype=np.float32).transform(map(clean,docs))
    word=hashed(titles,'word',(1,2))
    tag=hashed(tags,'word',(1,1))
    for col,x in enumerate([word,tag,None]):
        if x is None:
            x=hashed(titles,'char',(3,5))
        for i,(d,q) in enumerate(parts):
            if len(d)<1000:
                continue
            tf=TfidfTransformer(sublinear_tf=True)
            a=tf.fit_transform(x[d])
            b=tf.transform(x[q])
            y=rows[d,3].clip(-3,3)
            model=Ridge(alpha=6.,solver='lsqr',max_iter=14,tol=.001).fit(a,y)
            features[q,col]=model.predict(b)
            if col==1:
                w=TfidfTransformer(sublinear_tf=True)
                aa=hstack((w.fit_transform(word[d]),.5*a),format='csr')
                bb=hstack((w.transform(word[q]),.5*b),format='csr')
                features[q,3:]=neighbors(aa,bb,rows[d,3])
        print('Finished view',col,flush=True)
    np.save(ROOT/'transfer.npy',np.column_stack([features,style]))
    np.save(ROOT/'fold.npy',fold)


if __name__=='__main__':
    run()
