"""Synthetic invariants for the Stage 19D research runner."""
from eval.slots19 import features, np
from eval.planner19 import scores, ARMS


def test_slot_visibility():
    days = np.arange(50)
    v = np.arange(1.,51.)
    expected = features(days,v,40)
    v[33:] *= 100
    assert expected==features(days,v,40)
    v[32] *= 10
    assert expected!=features(days,v,40)
    assert expected==features(days[:40],np.arange(1.,41.),40)


def test_joint_no_double_discount():
    r = dict(u=100.,q=0.,low=0.,S=1.,learned=[1.,.5,.2])
    forecasts = dict(joint=r['learned'],slot=[1.]*3,pooled=[1.]*3)
    for name in ARMS:
        np.testing.assert_allclose(scores(r,forecasts,name),[100,150,170])


def test_order_values_are_cumulative():
    r = dict(u=999.,q=0.,low=-1.,S=1.,learned=[.9,.5,.2])
    forecasts = dict(joint=[1.,0.,.3],slot=[.8,2.,.1],pooled=[2.]*3)
    for name in ARMS:
        values = scores(r,forecasts,name)
        assert values[0]>=0 and np.all(np.diff(values)>=0)
