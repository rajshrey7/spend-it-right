"""Strictly synthetic temporal and group boundaries for 20D."""
import pytest
from eval.dense20 import local_vectors, neighbors, ridge_oof, np, vectorizer
from eval.intel20d import normalized, matched_length, training_set


def test_local_and_duration_exclude_immature_labels():
    dates = np.arange(20)
    z = np.arange(20, dtype=float)
    # Give the day-seven donor a unique best match in both rankings.
    # The six younger posts would also rank first if the lag were lost.
    vec = np.tile([.6, .8], (20,1))
    vec[12:] = [1., 0.]
    seconds = np.full(20,110.)
    seconds[12:] = 100.
    for f in [lambda y: local_vectors(vec,dates,y),lambda y: matched_length(dates,seconds,y)]:
        before = f(z)
        changed = z.copy()
        changed[13:] += 10
        np.testing.assert_allclose(before[-1], f(changed)[-1])
        changed[12] += 1000
        assert not np.allclose(before[-1], f(changed)[-1])


def test_cross_creator_and_seven_day_boundary():
    v = np.ones((6,1))
    owners = np.array([0,1,2,3,4,0])
    days = np.array([0,2,3,4,5,10])
    labels = np.array([500.,1.,3.,100.,100.,100.])
    actual = neighbors(v,np.arange(5),np.array([5]),owners,days,labels)
    np.testing.assert_allclose(actual,[[2,2,1,1]])


def test_oof_ridge_ignores_same_creator_and_later_outcomes():
    vectorizer()
    from scipy.sparse import csr_matrix
    ids = np.repeat(np.arange(12),4)
    days = np.tile([-750,-620,-550,161],12)
    tr = days<0
    matrix = csr_matrix(np.column_stack([np.arange(len(ids)), ids%3]),dtype=float)
    y = np.arange(len(ids),dtype=float)
    before = ridge_oof(matrix,tr,~tr,ids,days,y)
    same = y.copy()
    same[ids==0] += 900
    after = ridge_oof(matrix,tr,~tr,ids,days,same)
    np.testing.assert_allclose(before[2:4],after[2:4])
    future = y.copy()
    future[days>=-550] += 900
    np.testing.assert_allclose(before[2],ridge_oof(matrix,tr,~tr,ids,days,future)[2])


def test_short_history_masks_counts_and_scale_ratio():
    x = np.ones((120,128))
    ctx = np.ones((120,5,17))
    ctx[:,:,1] = [60,3,5,10,20]
    rows = np.zeros((120,4))
    features,_,w = training_set(x,ctx,rows,np.arange(120))
    short = features[120:]
    assert np.isnan(short[:,10]).any()
    assert set(short[np.isfinite(short[:,10]),10]) == {10,20}
    assert np.isnan(short[:,26:-11]).all() and np.isnan(short[:,-5:]).all()
    np.testing.assert_allclose(w[120:],.5)


def test_normalized_scores_use_calibration_only_and_scale_with_width():
    q = np.tile([-1.,0.,1.],(12,1))
    q[-1] *= 2
    fit = np.arange(12)<10
    y = np.full(12,1.25)
    p = normalized(q,y,fit,~fit)
    np.testing.assert_allclose(p[-1],2*p[-2],atol=1e-6)
    y[~fit] = -800
    np.testing.assert_array_equal(p,normalized(q,y,fit,~fit))
    with pytest.raises(ValueError):
        normalized(q,y,fit,fit)
