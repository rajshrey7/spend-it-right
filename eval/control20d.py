"""Regenerate Stage 20A panel controls for paired development-only comparisons."""
from eval.dense20 import panels, sample, OUT, np
from eval.intel20 import (OUT as BASE, ROOT, DEST, verify, quantiles, midpoint,
                          blend, estimate)
from src.intel.active import Caption20A
from eval.ensemble17 import correction


def inputs(rows):
    for path, digest in [
        (BASE/'base.npy','3008392e75ca10267cad3603bcb63784f6899df8194656726ae492e58b40d93e'),
        (BASE/'retrieval.npy','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f'),
        (DEST/'local.npy','0298a9a698b0fac24f00a1aed58288e68345a5aa5f5718cdb5aef56ed70d259d'),
        (ROOT/'contexts.npy','9cf9c42a7b90e565430b66617ca6fa5149ee7c6c6d1fd96c652dcce4849c6b61')]:
        verify(path,digest)
    ctx = np.load(ROOT/'contexts.npy',mmap_mode='r')
    ret = np.load(BASE/'retrieval.npy',mmap_mode='r')
    control = np.column_stack([rows[:,5:28],ret]).astype('f4')
    x = np.column_stack([ret[:,:9],ctx[:,0],control,np.load(DEST/'local.npy')])
    return x, ctx, control


def run():
    rows,masks,held = sample()
    y = rows[:,3]
    x,ctx,control = inputs(rows)
    for name,tr,ev,cal,check,mask in panels(rows,masks,held):
        if name == 'primary':
            base = np.column_stack([np.load(BASE/'base.npy',mmap_mode='r')[ev],control[ev,23:]])
            caption = Caption20A()
            ref = caption.predict(base,x[ev])
            ref[:,0] += caption.delta[0]
            ref[:,2] -= caption.delta[1]
            np.testing.assert_allclose(correction(y[ev][cal],ref[cal]),caption.delta)
        else:
            q = quantiles(control,y,tr,ev,28)
            old = blend(q,midpoint(control,y,tr,ev))
            ref = blend(old,estimate('half90',x,ctx,rows,tr,ev))
        print(name,abs(ref[mask,1]-y[ev][mask]).mean(),flush=True)
        np.save(OUT/('control_'+name+'.npy'),ref)


if __name__=='__main__':
    run()
