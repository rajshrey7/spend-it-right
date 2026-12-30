"""Selected development stack. Caption evidence never enters the planner."""
from pathlib import Path
import json
from src.intel import np, day, boost
from src.intel.fit import lgb
from src.planner.integrity import verify

ROOT=Path('work/research18')


def assets(name):
    folder=ROOT/name
    manifest=folder/'manifest.json'
    verify(manifest,json.loads(Path('config/selected18.json').read_bytes())[name])
    data=json.loads(manifest.read_bytes())
    for k,v in data.get('files',data).items():
        verify(folder/k,v)
    return folder,data


class Caption20A:
    def __init__(self):
        root,meta=assets('selected')
        self.model=boost.vectorizer(json.loads((root/'vocabulary.json').read_bytes()))
        with np.load(root/'text.npz',allow_pickle=False) as saved:
            self.model.idf_=saved['idf']
            self.basis=saved['basis']
        self.delta=meta['correction']
        self.models=[lgb.Booster(model_file=str(root/(n+'.txt'))) for n in ('low','mid','high','absolute')]
        if any(m.num_feature()!=105 for m in self.models):
            raise ValueError('Caption schema mismatch')

        path = ROOT.parent/'research20'/'caption90.txt'
        verify(path, 'c34db660e901cf0778c1baae39e63c073349975fcd648327dd3ed31bcea4cbc9')
        self.recency = lgb.Booster(model_file=str(path))

    def raw(self,x,extra):
        preds=[m.predict(np.asarray(x,dtype='f4'),num_threads=3) for m in self.models]
        q=np.sort(np.column_stack(preds[:3]),axis=1)
        q[:,1]=np.clip((q[:,1]+preds[3])/2,q[:,0],q[:,2])
        from eval.intel19 import blend
        old = self.recency.predict(extra,num_threads=3)
        return blend(q,old),old

    def predict(self,x,extra):
        from src.intel.windows import widen
        q,_ = self.raw(x,extra)
        return widen(q,self.delta)


class Caption(Caption20A):
    def __init__(self):
        super().__init__()
        from src.intel.transfer import Transfer
        self.transfer = Transfer()

    def predict(self,x,extra):
        q,old = self.raw(x,extra[:,:self.recency.num_feature()])
        return self.transfer.adjust(q,extra,old)

    def score(self,items,histories,base):
        from eval.retrieval18 import local_history
        from eval.channel_history import recurring
        from collections import defaultdict
        groups=defaultdict(list)
        for i,(meta,_) in enumerate(items):
            groups[meta['creator']].append((i,meta['index']))
        x=np.empty((len(items),105),dtype='f4')
        x[:,:34]=np.asarray(base)[:,:34]
        from eval.local19 import local as character_features
        from eval.context20 import context
        offset = self.recency.num_feature()
        extra = np.empty((len(items), self.transfer.expert.num_feature()), dtype='f4')
        vectors = np.empty((len(items),48),dtype='f4')
        owners = np.empty(len(items),dtype=int)
        dates = np.empty(len(items),dtype=int)
        for k,group in groups.items():
            rows=histories[k][:1+max(j for _,j in group)]
            days=np.array([day(str(r[0])) for r in rows])
            views=np.array([r[2] for r in rows],dtype=float)
            titles=[r[3] for r in rows]
            tags=[r[4] or '' for r in rows]
            which,usual,local=local_history(days,views,titles,tags)
            ix,j=map(np.asarray,zip(*group))
            selected=which.searchsorted(j)
            np.testing.assert_array_equal(which[selected],j)
            b=days.searchsorted(days-7,side='right')
            docs=[titles[i]+' '+tags[i] for i in j]
            prior=[' '.join(titles[t-10:t]) for t in b[j]]
            x[ix,34:59]=boost.encode(self.model,self.basis,docs,prior)
            x[ix,59:63]=recurring(self.model.transform(titles),views,b,j,usual[selected])
            x[ix,63:]=local[selected]
            chars, style = character_features(days,views,titles)
            queries, history = context(days,views,titles)
            np.testing.assert_array_equal(chars,which)
            np.testing.assert_array_equal(queries,which)
            extra[ix,:offset] = np.column_stack([local[selected,:9],history[selected,0],
                                         x[ix,:23],local[selected],style[selected]])
            extra[ix,offset:],vectors[ix],dates[ix],owners[ix] = self.transfer.local(
                k,rows,which,days,views,titles,usual,selected)
        extra[:,offset+8:offset+12] = self.transfer.cross(vectors,dates,owners)
        return self.predict(x,extra)


class Agents:
    def __init__(self,roster):
        from eval.planner17_inputs import fold_map
        root,_=assets('agents')
        self.folds=fold_map(sorted(k for k,v in roster.items() if v=='seen'))
        self.delivery=[lgb.Booster(model_file=str(root/f'pub{i}.txt')) for i in range(3)]
        self.audit=[(lgb.Booster(model_file=str(root/f'audit{i}.txt')),
                     json.loads((root/f'audit{i}.json').read_bytes())) for i in range(2)]

    def probability(self,ch,rows,lo,hi):
        from eval.auditor_v2 import extract,expit,logit
        x=extract(rows,lo,hi)[None,:]
        def score(m,ab):
            p=1-m.predict(x,num_threads=1)[0,0]
            return expit(ab[0]*logit(np.clip(p,1e-10,1-1e-10))+ab[1])
        if ch in self.folds:
            return float(score(*self.audit[self.folds[ch]]))
        return float(np.mean([score(*a) for a in self.audit]))

    def publish(self,rows,origin):
        from eval.weekly_delivery import inputs
        features=inputs(np.sort([r[0] for r in rows]),day(str(origin)))[0]
        return np.minimum.accumulate([m.predict([features],num_threads=1)[0] for m in self.delivery])
