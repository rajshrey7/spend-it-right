from src.intel.fit import matrix
from src.intel import *
import src.guard
from src.guard.usual import targets
from src.guard.prepare import partition
from datetime import date
from collections import defaultdict
from itertools import groupby
dev,held=partition()
a=matrix()
rows=a[(a[:,2]==10)&(a[:,1]<=end)]
def fields():
    for b in pq.ParquetFile('data/processed/posts.parquet').iter_batches(columns=['ch','d','id','views']):
        for ch,d,k,v in zip(*(x.to_pylist() for x in b.columns)):
            if ch in dev and d<cfg['tuning'][-1]:yield ch,(date.fromisoformat(d),k,v)
ptr=0
bad=[]
for idx,(key,g) in enumerate(groupby(fields(),key=lambda r:r[0])):
    values=[v for _,v in g]
    for t,y in targets(values,**json.loads(Path('config/visibility.json').read_text())):
        if rows[ptr][0]!=idx or rows[ptr][1]!=day(str(t)) or abs(y-rows[ptr][3])>1e-10:
            bad.append((ptr,idx,str(t),y,rows[ptr,:4].tolist()))
        ptr+=1
print('Independent comparisons',ptr,len(rows),'discrepancies',len(bad),bad[:3])
assert ptr==len(rows) and not bad
frozen=json.loads(Path('splits/v2/PROVISIONAL.json').read_text())
print('Frozen',frozen['mae'],frozen['interval'])
assert np.allclose(np.quantile(rows[rows[:,1]<start,3],[.1,.9]),frozen['interval'])
assert np.isclose(abs(rows[rows[:,1]>=start,3]).mean(),frozen['mae'])
print('Checks',np.quantile(rows[rows[:,1]<start,3],[.1,.9]),abs(rows[rows[:,1]>=start,3]).mean())
