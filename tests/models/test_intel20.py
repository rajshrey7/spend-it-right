"""Synthetic checks for creator separation, visibility and label integrity."""
from eval.context20 import context, np, end
from eval.intel20 import indices, shorter, route, weights, choose, ARMS, start, lag
import pytest


def test_short_history_ignores_hidden_posts():
    days = np.arange(100)
    v = np.arange(1.,101.)
    titles = ['weekly series '+str(j) for j in days]
    q,x = context(days,v,titles)
    for k,n in enumerate((60,3,5,10,20)):
        # Day 90 can see day 83 but no later results.
        views = v.copy()
        views[:84-n] *= 50
        views[84:] *= 50
        t = titles.copy()
        t[:84-n] = ['invisible']*(84-n)
        _,changed = context(days,views,t)
        np.testing.assert_allclose(x[q==90,k],changed[q==90,k])
        views[83] *= 50
        _,visible = context(days,views,t)
        assert not np.array_equal(x[q==90,k],visible[q==90,k])


def test_short_masks_all_pooled_or_long_features():
    x = np.ones((20,100))
    ctx = np.full((20,5,17),2.)
    ctx[:,0] = 3.
    a = shorter(x,ctx,np.arange(20))
    assert (a[:,:9]==1).all() and (a[:,9:26]==2).all()
    assert np.isnan(a[:,26:]).all()


def test_reliability_training_is_disjoint_and_chronological():
    ids = np.repeat(np.arange(40),2)
    days = np.tile([start-150,start-20],40)
    a,b = indices(ids,days,np.ones(80,bool))
    assert set(ids[a]).isdisjoint(ids[b])
    assert days[a].max()+lag<days[b].min()


def test_route_uses_mature_depth_and_similarity():
    x = np.zeros((3,26))
    x[:,10] = [60,20,10]
    x[:,18] = [.51,.2,.99]
    np.testing.assert_array_equal(route(x),[0,1,2])


def test_weight_and_tie_break():
    np.testing.assert_allclose(weights(np.array([0,90,180]),90),[.25,.5,1.])
    assert choose([{k:dict(mae=.5) for k in ARMS}])=='uniform'


def test_context_rejects_outside_research_dates():
    with pytest.raises(ValueError):
        context(np.array([end+1]),np.ones(1),['test'])
