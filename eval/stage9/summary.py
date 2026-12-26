from src.intel.fit import *
from src.intel.windows import correction,widen
import ast
data=matrix()[::2]
r=data[(data[:,1]>=start)&(data[:,1]<=end)]
ch,d,n,y=r[:,:4].T
ref=data[(data[:,1]<start-lag),3]
rng=np.random.default_rng(42)
key=np.unique(ch,return_inverse=True)[1]
nc=key.max()+1
boot=rng.multinomial(nc,np.ones(nc)/nc,3000)
def ci(values,mask):
 den=boot@np.bincount(key[mask],minlength=nc)
 vals=boot@np.bincount(key[mask],values[mask],minlength=nc)
 return np.round(np.quantile(vals/den,[.025,.975]),6)
for mode in ('plan','caption'):
 old=np.load('work/'+mode+'stage5.npy')
 test=d>=day('2019-07-01')
 early=(d>=day('2019-06-20'))&(d<=day('2019-06-24'))
 for label in ['stage5','history12','history28','historymix']+(['text12','text28','textmix'] if mode=='caption' else []):
  q=np.load('work/'+mode+label+'.npy')
  e=abs(y-q[:,1]);gain=abs(y-old[:,1])-e
  w=widen(q,correction(y[early],q[early]))
  print(mode,label,*[round(v,6) for v in (e.mean(),e[test].mean(),((y[test]>=w[test,0])&(y[test]<=w[test,2])).mean(),(w[test,2]-w[test,0]).mean())],ci(abs(y)-e,d>=start),ci(gain,d>=start),ci(gain,test),ci(abs(y)-e,test),ci(e,d>=start),ci(e,test))
for name in ('eb9',):
 lines=[line for line in Path('work/'+name+'.log').read_text().splitlines() if line.startswith('2019-')]
 assert len(lines)==10
 z=np.array([ast.literal_eval(line[line.index('['):]) for line in lines]).reshape(5,2,5,2)
 from itertools import product
 b=np.array(list(product(range(5),repeat=5)))
 for v in (z[:,0],z[:,1],z.sum(1)):
  print(name,v.sum(0).astype(int).tolist())
  for col in (1,2,3,4):
   diff=v[:,col]-v[:,0]
   print(col,np.percentile(diff[b].sum(1),[2.5,97.5],axis=0).T.tolist())
