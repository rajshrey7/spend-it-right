"""Development-only negative controls for timing, allocation and attribution."""
from collections import Counter

import pytest
from eval.audit17f import independent_limits
from eval.trace17f import diff
from eval.channel_history import recurring, np, lag
from eval.weekly_delivery import inputs, outcomes, DATES
from scipy.sparse import csr_matrix


def test_recurring_ignores_inside_lag_and_target_views():
    days = np.arange(50)
    x = csr_matrix(np.ones((50,1)))
    bounds = days.searchsorted(days-lag,side='right')
    def measure(views):
        return recurring(x,views,bounds,np.array([40]),np.array([100]))
    y = np.arange(50)
    before = measure(y)
    assert lag==7
    y[34:] = 999999
    np.testing.assert_array_equal(measure(y),before)
    y[33] = 999999
    assert not np.allclose(measure(y),before)


def test_upload_features_and_28_day_labels_are_separate():
    for d in DATES:
        prior = np.arange(d-120,d,2)
        modified = np.r_[prior,d,d+27,d+28]
        for a,b in zip(inputs(prior,d),inputs(modified,d)):
            np.testing.assert_array_equal(a,b)
        np.testing.assert_array_equal(outcomes(modified,d),[True,True,False])


def test_diff_only_changed_ordinals_and_missing():
    assert list(diff(Counter(a=2,b=1),Counter(a=1,b=2),{'a':[23],'b':[11,77]}))==[
        ['a',2,-1,None],['b',2,1,77]]


def test_independent_limit_checker():
    people = dict.fromkeys('abcde',(300,60000))
    order = dict.fromkeys('abcd',2)
    assert independent_limits(order,people,600000)==480000
    for invalid,roster in [(dict(a=1,b=1,c=1),people),(dict(order,a=4),people),
                           (order,dict(people,a=(1,110000))),
                           (dict(order,e=3),people),
                           (order,dict(people,**dict.fromkeys('abc',(1000000,60000))))]:
        with pytest.raises(ValueError):
            independent_limits(invalid,roster,600000)
