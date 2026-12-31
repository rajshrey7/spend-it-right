"""Private-history-free Caption inference on preassembled numeric features."""
from pathlib import Path
import gzip
import hashlib
import json
import numpy as np
from src.planner.integrity import verify

ROOT=Path('snapshot')
SELECTED=ROOT/'research18/selected'
EXPERT=ROOT/'research20/intel_v2/selected'


def validate():
    meta=json.loads(Path('config/artifacts_sha256.json').read_bytes())
    for name,checksum in meta['sha256'].items():
        verify(name,checksum)
    # The training manifest pins the original, uncompressed vocabulary bytes.
    manifest = json.loads((SELECTED/'manifest.json').read_bytes())
    with gzip.open(SELECTED/'vocabulary.json.gz', 'rb') as lexicon:
        digest = hashlib.file_digest(lexicon, 'sha256').hexdigest()
    if digest != manifest['files']['vocabulary.json']:
        raise ValueError('Caption vocabulary mismatch')
    return meta


class PortableCaption:
    def __init__(self):
        validate()
        import lightgbm as lgb
        self.models=[lgb.Booster(model_file=str(SELECTED/(k+'.txt'))) for k in ('low','mid','high','absolute')]
        self.recency=lgb.Booster(model_file=str(ROOT/'research20/caption90.txt'))
        self.expert=lgb.Booster(model_file=str(EXPERT/'expert.txt'))
        self.factor=json.loads((EXPERT/'manifest.json').read_bytes())['correction']

    def predict(self,x,extra):

        x=np.asarray(x,dtype='f4')
        extra=np.asarray(extra,dtype='f4')
        if x.shape!=(len(x),105) or extra.shape!=(len(x),self.expert.num_feature()):
            raise ValueError('Unexpected Caption feature schema')
        def infer(m,features):
            return m.predict(features,num_threads=1)
        preds=[infer(m,x) for m in self.models]
        q=np.sort(np.column_stack(preds[:3]),axis=1)
        q[:,1]=np.clip((q[:,1]+preds[3])/2,q[:,0],q[:,2])
        old=infer(self.recency,extra[:,:self.recency.num_feature()])
        q[:,1]=np.clip((q[:,1]+old)/2,q[:,0],q[:,2])
        q[:,1]=np.clip(q[:,1]+.5*(infer(self.expert,extra)-old),q[:,0],q[:,2])
        amount=self.factor*(q[:,2]-q[:,0]+1e-6)
        q[:,0]-=amount
        q[:,2]+=amount
        return q

if __name__=='__main__':
    model=PortableCaption()
    pred=model.predict(np.zeros((1,105)),np.zeros((1,model.expert.num_feature())))
    if pred.shape!=(1,3) or not np.isfinite(pred).all():
        raise ValueError('Caption prediction failed')
    print('Offline numeric Caption smoke',pred)
