"""Build private development Caption assets and verify the selected 20D treatment."""
import json
from eval.control20d import inputs, ROOT
from eval.dense20 import OUT, EMBED_FROM, titles, creator_groups, sample, vectorizer, lag, np
from eval.intel20 import model, weights
from eval.intel20d import priors, normalized
from eval.reproduce import sha
from src.planner.integrity import verify

DEST = OUT/'selected'


def export_transfer(rows,train,scale):
    vectorizer()
    from sklearn.feature_extraction.text import HashingVectorizer
    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import normalize
    from sklearn.linear_model import Ridge
    from scipy.sparse import hstack, csr_matrix
    keys = []
    docs = titles(rows,keys)
    hashed = HashingVectorizer(ngram_range=(1,2),n_features=32768,dtype=np.float32).transform(docs)
    ids,days,_,y = rows[:,:4].T
    early = train & (days+lag<=EMBED_FROM)
    basis = TruncatedSVD(48,n_iter=4,random_state=42).fit(hashed[early])
    vec = normalize(basis.transform(hashed))
    matrix = hstack([hashed,csr_matrix(.35*vec)],format='csr')
    group = creator_groups(ids,train)
    fold = group[ids.astype(int)]
    coefficients = []
    for k in range(-1,4):
        fit = train & (fold!=k)
        estimator = Ridge(alpha=12,solver='lsqr',max_iter=15,tol=.001).fit(matrix[fit],y[fit])
        coefficients.append(np.r_[estimator.coef_,estimator.intercept_])
    np.savez(DEST/'transfer.npz', basis=basis.components_, vectors=vec[train],
             owners=ids[train], days=days[train], labels=y[train],
             groups=group, ridge=np.stack(coefficients))
    # Only static length and historically available subscriber level. No tuning labels.
    np.savez(DEST/'scale.npz', keys=np.asarray(keys,dtype='S'), days=days, owners=ids,
             seconds=np.load(ROOT/'seconds.npy'), subscribers=scale[:,0])


def run():
    DEST.mkdir(exist_ok=True)
    rows,(train,tune,cal,check,proxy),_ = sample()
    verify(OUT/'primary.npy','0a25acc9b0b0e8fed9a6e9de09fccbd7f1758ea2c5b7bf02baf7361326440ff1')
    verify(OUT/'control_primary.npy','46cf13f09078f8e4e3ec19dff082526298e4707bd09c6aa99f1a833f244d3ff1')
    verify(ROOT/'seconds.npy','be5570cf832947a5da83ea87b13645bd348a8f2428e9311e5ab60ac97dda6b11')
    scale = priors(rows)
    export_transfer(rows,train,scale)
    x,_,_ = inputs(rows)
    features = np.column_stack([x,np.load(OUT/'primary.npy'),scale])
    fit = model(features[train],rows[train,3],weights(rows[train,1],90))
    fit.save_model(str(DEST/'expert.txt'))
    ref = np.load(OUT/'control_primary.npy')
    y = rows[tune,3]
    corrected = normalized(ref,y,cal,check)
    factor = (ref[0,0]-corrected[0,0])/(ref[0,2]-ref[0,0]+1e-6)
    manifest = dict(correction=float(factor),files={name:sha(DEST/name) for name in
                    ('transfer.npz','scale.npz','expert.txt')})
    (DEST/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Verified asset manifest digest',sha(DEST/'manifest.json'),flush=True)


if __name__=='__main__':
    run()
