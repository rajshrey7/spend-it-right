"""Independent scalar checks for the development spike specialist."""
from eval.auditor_v3 import np
import pytest
from eval.auditor_v3 import SHIFT, WIDTH, columns, groups, laplace, noisy_or, logistic


def brute_force(d,y,k):
    stats = []
    for t in range(d[0],d[-1]-12):
        inside = y[(d>=t)&(d<t+14)]
        left,right = y[d<t][-k:],y[d>=t+14][:k]
        side = np.r_[left,right]
        if len(inside)<2 or not len(side):
            continue
        center = np.median(side)
        mad = np.median(abs(side-center))
        q1,q3 = np.percentile(side,[25,75])
        sigma = max(.2,(mad+(q3-q1)/2)/(2*np.log(2)))
        residual = inside-center
        ll = sum(abs(residual)-abs(residual-SHIFT))
        edge = max(np.median(x) for x in (left,right) if len(x))
        n = len(inside)
        stats.append([ll/sigma,ll,ll/n,ll/sigma/n,min(residual)/sigma,
                      np.median(residual)/sigma,np.mean(residual>.8*SHIFT)*np.sqrt(n),
                      (np.median(inside)-edge)/sigma,t,n])
    if not stats:
        return np.zeros(WIDTH)
    best = max(stats,key=lambda s:s[0])
    rivals = [s[0] for s in stats if abs(s[8]-best[8])>=14]
    rival = max(rivals,default=0)
    return np.r_[np.max(stats,axis=0)[:8],best[0]-rival,best[0]/(1+max(0,rival)),
                 np.log1p(best[9]),float(bool(rivals))]


@pytest.mark.parametrize("k",[6,10])
def test_entire_laplace_scan_against_scalar_reference(k):
    rng = np.random.default_rng(42)
    for d in (np.array([0,1,14,15,28,41,42]),np.sort(rng.integers(0,95,130)),
              np.array([0,13]),np.arange(0,121,20),np.array([0,0,1,41,41,42])):
        y = np.log1p(rng.integers(0,50000,len(d)))
        np.testing.assert_allclose(laplace(d,y,k),brute_force(d,y,k),atol=1e-10)


def test_boxcar_is_bounded_and_temporary():
    days = np.arange(70)
    single = np.full(70,3.)
    single[31] += 100
    box = np.full(70,3.)
    box[28:42] += SHIFT
    step = np.full(70,3.)
    step[28:] += SHIFT
    score = laplace(days,box,6)
    assert score[1] == pytest.approx(14*SHIFT)
    assert score[0]>laplace(days,single,6)[0]
    assert score[7]>laplace(days,step,6)[7]
    assert np.isfinite(score).all()


def test_v3_cohorts_and_donor_pools_are_disjoint():
    histories = dict.fromkeys(range(1350))
    matched = groups(histories,False)
    fresh = groups(histories,True)
    for train,cal,scale,stack,valid in (matched,fresh):
        assert set(cal)==set(scale)|set(stack)
        assert len(set(train)|set(scale)|set(stack)|set(valid))==sum(map(len,(train,scale,stack,valid)))
    assert not set(matched[-1]) & set(fresh[-1])
    assert len(fresh[-1])==180


def test_specialist_feature_isolation_and_combination():
    x = np.arange(4+2*WIDTH)[None,:]
    np.testing.assert_array_equal(columns(x,"base"),x[:,:4])
    np.testing.assert_array_equal(columns(x,"six"),x[:,:4+WIDTH])
    np.testing.assert_array_equal(columns(x,"ten")[:,4:],x[:,4+WIDTH:])
    assert noisy_or(np.array([[.5,.2,.1]]))[0]==pytest.approx(.64)
    y = np.array([0,0,0,1,2,3])
    z = np.arange(len(y))[:,None]
    calibrated = logistic(z,y,y>0)(z)
    assert np.all(np.diff(calibrated)>0) and np.all((calibrated>0)&(calibrated<1))
