from src.planner.snapshot import *
import sys
sys.path.insert(0,'work/stage9deps')
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from src.intel.windows import correction
from itertools import groupby

ids,_=development()
# The frozen matrix alternates complete and cold-start histories.
a=matrix()[::2]
assert a[:,1].max()<=stop and (a[:,2]==10).all()
tr=(a[:,1]<start-lag)
va=(a[:,1]>=start)&(a[:,1]<=end)
idx=np.r_[np.random.default_rng(42).choice(np.where(tr)[0],min(125000,tr.sum()),replace=False),np.where(va)[0]]
take=np.zeros(len(a),bool);take[idx]=True
ix=np.flatnonzero(take)
Y=a[ix,3];D=a[ix,1];C=a[ix,0].astype(int);T=D<start;V=~T
print(T.sum(),V.sum(),np.mean(abs(Y[V])))
extra=[];docs=[];past=[];offset=0
for ch,g in groupby(stream(ids,['ch','d','id','views','title','tags']),lambda t:t[0]):
 p=sorted((day(d),key,v,t,t+' '+(tags or '')) for _,d,key,v,t,tags in g)
 days=np.array([r[0] for r in p]);log=np.log1p([r[2] for r in p])
 bound=days.searchsorted(days-lag,'right')
 good=np.where((bound>=10)&(days<=stop))[0]
 if not len(good):continue
 assert np.array_equal(a[offset:offset+len(good),1],days[good])
 for i in good[take[offset:offset+len(good)]]:
  j=bound[i];z=log[max(0,j-20):j];u=z[-10:];std=z.std()
  med=[]
  for n in (3,5,10,20):
   w=z[-n:];order=w.argsort();cw=(1+np.arange(len(w)))[order].cumsum()
   med.append(w[order[cw.searchsorted(cw[-1]/2)]])
  gaps=np.diff(days[j-len(z):j])
  extra.append(med+[std,((z-z.mean())**3).mean()/(std+.01)**3,np.median(gaps[-4:])-np.median(gaps),med[0]-med[-1],u.std()/(std+.05),days[i]-days[j-1],len(z)])
  docs.append(p[i][4]);past.append(' '.join(r[3] for r in p[j-10:j]))
 offset+=len(good)
assert offset==len(a) and D[T].max()+lag < start
print('features ready')
tf=TfidfVectorizer(max_features=12000,dtype=np.float32,sublinear_tf=True)
x=tf.fit_transform([t for t,b in zip(docs,T) if b])
sv=TruncatedSVD(24,random_state=42,n_iter=3).fit(x)
x=tf.transform(docs)
dense=np.c_[sv.transform(x),np.asarray(x.multiply(tf.transform(past)).sum(1))]

rows=matrix()
mask=(rows[:,1]>=start)&(rows[:,1]<=stop)&np.isin(rows[:,2],[3,10])
for mode,n in [('plan',16),('caption',23)]:
 old=np.sort(np.load(tmp/f'{mode}-31.npy')[(rows[mask,2]==10)&(rows[mask,1]<=end)],axis=1)[:V.sum()]
 X=np.c_[a[ix,5:5+n],extra]
 tests={'stage5':old}
 for k in (12,28):
  for label in (['history','text'] if mode=='caption' else ['history']):
   F=np.c_[X,dense] if label=='text' else X
   def fit(q):
    m=lgb.train(dict(objective='quantile',alpha=q,num_leaves=k,min_data_in_leaf=80,learning_rate=.055,num_threads=3,verbosity=-1,seed=42),lgb.Dataset(F[T],label=Y[T]),120)
    return m.predict(F[V],num_threads=3)
   pred=np.sort(np.array([fit(q) for q in (.1,.5,.9)]).T,axis=1)
   tests[label+str(k)]=pred
   if k==28:
    A=np.nan_to_num(F);A=(A-A[T].mean(0))/(A[T].std(0)+.001)
    ridge=Ridge(alpha=100).fit(A[T],Y[T]).predict(A[V])
    tree=ExtraTreesRegressor(n_estimators=30,min_samples_leaf=55,criterion='absolute_error',n_jobs=3,random_state=42,max_features=.65,max_samples=5000,bootstrap=True).fit(A[T],Y[T]).predict(A[V])
    mix=pred.copy();mix[:,1]=.8*pred[:,1]+.1*(ridge+tree)
    tests[label+'mix']=mix
 for label,q in tests.items():
  np.save('work/'+mode+label+'.npy',q)
