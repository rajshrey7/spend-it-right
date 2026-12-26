from src.intel import *
from src.intel.fit import matrix
from src.intel.windows import correction,widen,mature,correction_indices
from src.intel.spending import smear
import csv

def rows():
    data=matrix()
    ch,t,n,y=data[:,:4].T
    val=np.flatnonzero((t>=start)&(t<=stop)&np.isin(n,[3,10]))
    grid=json.loads((out/'grid.json').read_text())['results']
    groups={}
    exports=[]
    for mode_name in ['caption','plan']:
        leaf=grid[mode_name]['chosen']
        q=np.sort(np.load(tmp/f'{mode_name}-{leaf}.npy'),axis=1)
        for count in [3,10]:
            take=(n[val]==count)&correction_indices(t[val],day('2019-08-05'))
            hold=val[take]
            if max(t[hold])+lag>=day('2019-08-05'):raise RuntimeError('Late calibration')
            groups[mode_name+str(count)]={k:correction(y[hold],q[take],v) for k,v in [('symmetric',False),('separate',True)]}
        if mode_name=='plan':
            old=np.load(tmp/f'oof-{leaf}.npy')
            assert max(old[:,0])<start and min(t[hold])>=cal
            # These later labels were never used for tuning or fitting the predictor.
            current=val[correction_indices(t[val],day('2019-08-05'))&(n[val]==10)]
            extra=np.column_stack([t[current],data[current,9],y[current]-q[(n[val]==10)&(t[val]>=cal),1]])
            history=np.vstack((old,extra))
            assert max(history[:,0])==stop and all(mature(history[:,0],stop+lag+1,True))
            for cap in settings['caps']:
                exports.append(smear(history,cap))
    save('production.json',dict(parameters=groups,OOF=exports,calibration_start=settings['calibrate'][0],last=settings['calibrate'][1],for_date='2019-08-05',note='No interval scores on July 8–28. Correction only. Out-of-sample snapshots through July 28. Tuning-residual rows excluded.'))
    print('PROVISIONAL correction lock',groups,'cap summaries',exports,flush=True)
if __name__=='__main__':rows()
