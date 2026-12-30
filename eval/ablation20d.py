"""Isolate the 20D feature change using the original Stage 20A point model."""
from eval.intel20d import (inputs, priors, sample, panels, OUT, np, weights, measure,
                          normalized, correction, widen, json)
from eval.intel20 import model, blend


def run():
    rows,masks,held = sample()
    x,ctx,_ = inputs(rows)
    scale = priors(rows)
    results = {}
    for name,tr,ev,cal,check,proxy in panels(rows,masks,held):
        extra = np.load(OUT/(name+'.npy'))
        ref = np.load(OUT/('control_'+name+'.npy'))
        y,ids = rows[ev,3],rows[ev,0]
        old = widen(ref,correction(y[cal],ref[cal]))
        groups = {'seen':~proxy,'proxy':proxy} if name=='primary' else {name:proxy}
        volatile = ctx[ev,0,7]>np.median(ctx[tr,0,7])
        w = weights(rows[tr,1],90)
        # The saved reference already blends the old L1 midpoint at 50%.
        # Apply the difference at equal weight, keeping the endpoint guard.
        base = model(x[tr],rows[tr,3],w).predict(x[ev],num_threads=3)
        for variant, features in [('transfer',extra),('transfer_scale',np.column_stack([extra,scale]))]:
            fit = model(np.column_stack([x[tr],features[tr]]),rows[tr,3],w)
            mid = fit.predict(np.column_stack([x[ev],features[ev]]),num_threads=3)
            q = ref.copy()
            q[:,1] = np.clip(ref[:,1]+.5*(mid-base),q[:,0],q[:,2])
            p = normalized(q,y,cal,check)
            for key,mask in groups.items():
                result = measure(p,old,y,ids,mask,check,volatile)
                results.setdefault(key,{})[variant] = result
                print(key,variant,result['mae'],result['lift'],flush=True)
        (OUT/'ablation.json').write_text(json.dumps(results,indent=2,allow_nan=False))


if __name__=='__main__':
    run()
