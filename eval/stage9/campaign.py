from src.audit.auditor import *
from scipy.optimize import minimize
def burst(rows):
 d=np.array([r[0].toordinal() for r in rows])
 y=np.array([r[2] for r in rows])
 t=np.unique(np.r_[d,d-13])
 l,a,b,r=d.searchsorted([t-42,t,t+14,t+56])
 best=0
 for i,j,k,m in zip(l,a,b,r):
  if k-j<2 or m-i-k+j<4:continue
  flank=np.sort(np.r_[y[i:j],y[k:m]])
  u=(flank.searchsorted(y[j:k])+flank.searchsorted(y[j:k],'right'))/(2*len(flank))
  best=max(best,(u.mean()-.5)*np.sqrt(12*len(u)*len(flank)/(len(u)+len(flank))))
 return best
h,lo,hi=load_histories()
early=hi-timedelta(days=365)
def raw(rows,end):
 return signals(rows,lo,end)+[burst(rows)]
ref9=np.sort([raw(a,early) for rows in h.values() if len(a:=[r for r in rows if r[0]<early])>=10],axis=0)
def feat(rows):
 return [np.searchsorted(col,v)/len(col) for col,v in zip(ref9.T,raw(rows,hi))]+[np.log(len(rows))/8,(rows[-1][0]-lo).days/1000-(rows[0][0]-lo).days/1000]
clean={k:feat(v) for k,v in h.items()}
print('reference ready')
X=[];Y=[];C=[]
def collect(e,t):
 keys=sorted(e)
 X.append([clean[k] if e[k]==h[k] else feat(e[k]) for k in keys])
 Y.append([t.get(k,'') for k in keys])
 C.append([list(clean).index(k)%5 for k in keys])
 return {}
base=audit(h,draws_count=100,evaluate=collect)
x=np.array(X);y=np.array(Y);c=np.array(C)
meta=np.zeros(c.shape)

# A training example must differ in BOTH creator fold and seed fold.
for s in range(5):
 for g in range(5):
  test=(np.arange(100)[:,None]%5==s)&(c==g)
  train=(np.arange(100)[:,None]%5!=s)&(c!=g)
  a=np.c_[x[train],np.ones(train.sum())]
  target=(y[train]!='').astype(float)
  def objective(w):
   z=a@w
   return (np.logaddexp(0,z)-target*z).sum()+w[:-1]@w[:-1]
  weights=minimize(objective,np.zeros(7),method='BFGS').x
  meta[test]=x[test]@weights[:-1]+weights[-1]
rng=np.random.default_rng(42).integers(100,size=(10000,100))
def report(v):
 print(v.mean(0),np.percentile(v[:,-1][rng].mean(1),[2.5,97.5]),*[np.percentile((v[:,-1]-b)[rng].mean(1),[2.5,97.5]) for b in (jump,old)])
def score(z):
 hits=np.take_along_axis(y,np.argsort(-z,axis=1,kind='stable')[:,:10],axis=1)
 return np.stack([(hits==k).sum(1) for k in ('spike','deletion','swap')]+[(hits!='').sum(1)],1)
jump=np.array([r['total'] for r in base]);old=score(x[:,:,:3].max(2))[:,-1]
print('jump',jump.mean())
for z in (x[:,:,:3].max(2),x[:,:,:4].max(2),meta): report(score(z))
