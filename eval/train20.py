"""Fit the selected caption midpoint using verified development caches only."""
from eval.intel20 import ROOT, OUT, DEST, sample, model, weights, verify, np, check_split
from eval.ensemble17 import correction
from eval.reproduce import sha
from src.intel.active import Caption20A


def run():
    rows, (train, tune, cal, check, proxy), _ = sample()
    check_split(rows[:,0], train, tune, cal, proxy)
    for path, digest in [
        (OUT/'base.npy','3008392e75ca10267cad3603bcb63784f6899df8194656726ae492e58b40d93e'),
        (OUT/'retrieval.npy','a175d3661d005915c21fe18a9e622242d9223789b150a18c8241f7fe5172893f'),
        (OUT/'blend.npy','35122b1aecb3ecdf1c06bc9be54a0e7acc2b38389e7ab8b1284b2e28e5af75b5'),
        (DEST/'local.npy','0298a9a698b0fac24f00a1aed58288e68345a5aa5f5718cdb5aef56ed70d259d'),
        (ROOT/'contexts.npy','9cf9c42a7b90e565430b66617ca6fa5149ee7c6c6d1fd96c652dcce4849c6b61')]:
        verify(path,digest)
    ret = np.load(OUT/'retrieval.npy')
    control = np.column_stack([rows[:,5:28],ret]).astype('f4')
    x = np.column_stack([ret[:,:9],np.load(ROOT/'contexts.npy',mmap_mode='r')[:,0],
                         control,np.load(DEST/'local.npy')])
    expert = model(x[train],rows[train,3],weights(rows[train,1],90))
    path = ROOT/'caption90.txt'
    candidate = ROOT/"candidate90.txt"
    expert.save_model(str(candidate))
    verify(candidate,"c34db660e901cf0778c1baae39e63c073349975fcd648327dd3ed31bcea4cbc9")
    candidate.replace(path)
    base = np.column_stack([np.load(OUT/'base.npy',mmap_mode='r')[tune],ret[tune]])
    ref = np.load(OUT/'blend.npy')
    target = rows[tune,3]
    delta = correction(target[cal],ref[cal])
    caption = Caption20A()
    q = caption.predict(base,x[tune])
    np.testing.assert_allclose(q[:,::2],ref[:,::2],atol=1e-9)
    np.testing.assert_allclose(delta,caption.delta,atol=1e-9)
    for mask in (~proxy,proxy):
        july = mask & check
        coverage = ((target>=q[:,0]) & (target<=q[:,2]))[july].mean()
        lift = 1-abs(target-q[:,1])[mask].mean()/abs(target[mask]).mean()
        expected = (.14266268,.81460674) if mask is proxy else (.21216621,.80575540)
        np.testing.assert_allclose([lift,coverage],expected,atol=1e-7)
        print(lift,coverage,flush=True)
    print(sha(path))


if __name__ == '__main__':
    run()
