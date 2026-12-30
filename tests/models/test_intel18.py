"""Stage 18A synthetic isolation checks."""
import pytest
from eval.retrieval18 import history, np, end
from eval.intel18 import gain_ci
from eval.intel18_base import nested
from eval.channel_history import day


def test_caption_neighbors_are_mature_only():
    days = np.arange(60)
    v = np.arange(60,dtype=float)+123
    titles = ['game '+str(i) for i in days]
    tags = ['game']*60
    idx,u,x = history(days,v,titles,tags)
    j = np.flatnonzero(idx==40)[0]
    v[34:] *= 100
    for i in range(34,60):
        if i!=40:
            titles[i]=tags[i]='unrelated future'
    _,_,changed = history(days,v,titles,tags)
    np.testing.assert_array_equal(changed[j],x[j])
    assert u[j]==np.median(v[24:34])
    v[33]*=200
    assert not np.array_equal(history(days,v,titles,tags)[2][j],x[j])


def test_short_history_and_tuning_boundary():
    assert history(np.arange(12),np.ones(12),['a']*12,['']*12) is None
    with pytest.raises(ValueError,match='Chronology'):
        history(np.array([end+1]),np.ones(1),['test'],[''])


def test_proxy_excluded_from_training_and_calibration():
    dates = np.repeat([day(d) for d in ('2019-06-02','2019-06-03','2019-06-10','2019-07-01')],2)
    creator = np.tile([3,7],4)
    train,tune,fit,check,proxy = nested(dates,creator,[7])
    assert np.flatnonzero(train).tolist()==[0]
    assert np.flatnonzero(fit).tolist()==[0]
    assert not np.any(fit & (check|proxy))
    assert proxy.sum()==2 and tune.sum()==4


def test_bootstrap_resamples_whole_creators():
    # Within each creator the error ratio is exactly one half.
    np.testing.assert_allclose(gain_ci(np.array([0,2,1]),np.array([2,2,2]),np.array([1,1,2])),[.5,.5])
