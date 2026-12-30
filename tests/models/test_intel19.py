"""Synthetic-only safety checks for the local title experiment."""
import pytest
from eval.local19 import local, np, end
from eval.intel19 import check_split, folds, blend


def test_seven_days_and_future_invariance():
    days = np.arange(60)
    v = np.arange(1,61,dtype=float)
    t = [f"Game series part {i}" for i in days]
    ix,x = local(days,v,t)
    assert ix[0]==16
    v[34:] *= 1000
    t[41:] = ['replacement']*19
    _,changed = local(days,v,t)
    np.testing.assert_allclose(x[ix<=40],changed[ix<=40])
    v[33] *= 10
    _,visible = local(days,v,t)
    assert not np.allclose(x[ix==40],visible[ix==40])


def test_calendar_guard():
    with pytest.raises(ValueError):
        local(np.array([end+1]),np.array([10]),['x'])


def test_all_panels_disjoint():
    prior = set(range(135))
    for panel in folds(prior.copy()):
        for group in panel:
            assert prior.isdisjoint(group)
            prior.update(group)
    assert len(prior)==1350


@pytest.mark.parametrize('ids',[[1,2,1],[1,2,2]])
def test_reject_overlap(ids):
    with pytest.raises(ValueError):
        check_split(np.array(ids),np.array([True,False,False]),np.array([False,True,True]),
                    np.array([True,False]),np.array([False,True]))


def test_median_only():
    q = np.array([[-1.,0.,1.],[-2.,0.,1.]])
    result = blend(q,np.array([-20.,30.]))
    np.testing.assert_array_equal(result[:,::2],q[:,::2])
    assert (np.diff(result,axis=1)>=0).all()
