"""Synthetic tests for the research-only views scan."""
from datetime import date
import pytest
from eval.audit19 import scan, rerank, extract, np, groups


def test_repeated_elevation_beats_one_viral_video():
    d = np.arange(60)*2
    v = np.full(60,100.)
    single = v.copy()
    single[25] = 500000
    v[22:29] *= 4
    assert scan(d,v)[0] > scan(d,single)[0]
    np.testing.assert_allclose(scan(d,v),scan(d,10*v),atol=1e-7)


def test_sparse_and_boundary_histories():
    assert not scan([0,25,56],[2,3,4]).any()
    for k in (0,23):
        v = np.full(30,100.)
        v[k:k+7] *= 3
        assert np.isfinite(scan(np.arange(30)*2,v)).all()
        assert scan(np.arange(30)*2,v)[1] > 0


def test_high_confidence_order_protected():
    p = np.array([.99,.5,.49,.11])
    s = rerank(p,np.array([0,0,1,1]))
    np.testing.assert_array_equal(s[:2],p[:2])
    assert max(s[2:]) < min(s[:2])


def test_date_guard_before_feature_computation():
    edge = date(2019,6,1)
    with pytest.raises(ValueError,match='Outside development'):
        extract([(edge,)],date(2018,1,1),edge)


def test_both_validation_groups_disjoint():
    rosters = []
    for second in (False,True):
        train,cal,_,_,valid = groups(dict.fromkeys(range(1350)),second)
        assert not (train.keys() & valid.keys() or cal.keys() & valid.keys() or train.keys() & cal.keys())
        rosters.append(set(valid))
    assert rosters[0].isdisjoint(rosters[1])


def test_component_keeps_nonspike_mass_and_bounds():
    from eval.audit19 import replace_spike
    parts = np.array([[.1,.1,.5,.3],[.6,.2,.1,.1],[0,0,.7,.3]])
    for rate in [0.,1.]:
        score = replace_spike(parts, np.full(3,rate))
        assert np.all(score >= parts[:,2:].sum(axis=1))
        assert np.all(score <= 1)
        assert score[2] == 1.
