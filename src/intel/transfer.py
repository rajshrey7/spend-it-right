"""Point-in-time 20D feature assembly for the development Caption scorer."""
import json
from pathlib import Path
from src.intel import np, start, lag
from src.intel.fit import lgb
from src.planner.integrity import verify


class Transfer:
    def __init__(self):
        from src.planner.snapshot import development
        root = Path('work/research20/intel_v2/selected')
        manifest = root/'manifest.json'
        verify(manifest, Path('config/selected20d.sha256').read_text().strip())
        meta = json.loads(manifest.read_bytes())
        for name,digest in meta['files'].items():
            verify(root/name,digest)
        self.correction = meta['correction']
        self.expert = lgb.Booster(model_file=str(root/'expert.txt'))
        with np.load(root/'transfer.npz',allow_pickle=False) as archive:
            self.training = dict(archive)
        with np.load(root/'scale.npz',allow_pickle=False) as archive:
            self.scale = dict(archive)
        self.owners = {key:i for i,key in enumerate(development()[0])}
        self.positions = {key:i for i,key in enumerate(self.scale['keys'].tolist())}
        if lag != 7 or self.training['days'].max()+lag >= start:
            raise ValueError('Invalid donor chronology')

    def metadata(self, key, owner, day):
        pos = self.positions.get(key.encode())
        if pos is None:
            return np.nan,np.nan
        if self.scale['days'][pos] != day or self.scale['owners'][pos] != owner:
            raise ValueError('Development post alignment')
        return self.scale['seconds'][pos],self.scale['subscribers'][pos]

    def local(self, channel, rows, which, days, views, titles, usual, selected):
        from eval.dense20 import local_vectors
        from eval.intel20d import matched_length
        from sklearn.feature_extraction.text import HashingVectorizer
        from sklearn.preprocessing import normalize
        from scipy.sparse import hstack, csr_matrix
        owner = self.owners.get(channel,-1)
        dates = days[which]
        if np.any(dates[selected] < start):
            raise ValueError('Prediction precedes the development fit')
        docs = [titles[j] for j in which]
        hashed = HashingVectorizer(ngram_range=(1,2),n_features=32768,dtype=np.float32).transform(docs)
        vec = normalize(hashed @ self.training['basis'].T)
        group = int(self.training['groups'][owner]) if owner >= 0 else -1
        coef = self.training['ridge'][group+1]
        design = hstack([hashed[selected],csr_matrix(.35*vec[selected])],format='csr')
        ridge = design@coef[:-1]+coef[-1]
        # The lookup is keyed by historical post and observation date. An
        # unobserved scale or duration stays missing for LightGBM.
        seconds,subs = np.array([self.metadata(rows[j][1],owner,days[j]) for j in which],dtype='f4').T
        residual = np.log((views[which]+1)/(usual+1))
        semantic = local_vectors(vec,dates,residual)[selected]
        duration = matched_length(dates,seconds,residual)[selected]
        scale = np.column_stack([subs[selected],np.log1p(usual[selected])-subs[selected],duration])
        extra = np.column_stack([semantic,np.full((len(selected),4),np.nan),ridge,scale])
        return extra,vec[selected],dates[selected],owner

    def cross(self, vectors, days, owners):
        from eval.dense20 import neighbors
        data = self.training
        n = len(data['days'])
        return neighbors(np.vstack([data['vectors'],vectors]),np.arange(n),np.arange(n,n+len(days)),
                         np.r_[data['owners'],owners],np.r_[data['days'],days],
                         np.r_[data['labels'],np.zeros(len(days))])

    def adjust(self, q, extra, old):
        from src.intel.windows import widen
        if extra.shape[1] != self.expert.num_feature():
            raise ValueError('Transfer feature mismatch')
        new = self.expert.predict(extra,num_threads=3)
        q[:,1] = np.clip(q[:,1]+.5*(new-old),q[:,0],q[:,2])
        amount = self.correction*(q[:,2]-q[:,0]+1e-6)
        return widen(q,(amount,amount))
