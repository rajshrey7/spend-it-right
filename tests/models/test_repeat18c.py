"""Synthetic checks for the development-only repeated exposure experiment."""
import pytest
from .historical_helpers import repeated, original, gate, e


def test_repeat_penalty_is_marginal():
    row = dict(u=99, q=0., S=1., low=e.np.log(.5), learned=[1.,.5,.25])
    result = repeated(row,0.,1.,.1,True,True)
    assert original is e.objective
    assert result[0]==original(row,0.,1.,.1,True,True)[0]
    e.np.testing.assert_allclose(e.np.diff(result,prepend=0.), [94.,44.5,21.])


def test_no_downside_or_publication_adds_no_penalty():
    row = dict(u=99,q=0.,S=1.,low=0.,learned=[1.,.5,0.])
    assert repeated(row,0.,1.,.1,True,True)==[99.,148.5,148.5]
    with pytest.raises(ValueError):
        repeated(dict(row,learned=[.8,.9,.5]),0.,1.,.1,True,True)


def test_gain_cannot_hide_larger_budget_loss_or_stress_regression():
    changes={b:dict(clean=[1],stress=[0],gain=[0]) for b in e.BUDGETS}
    assert gate(changes)
    for key in changes[1000000]:
        assert not gate({**changes,1000000:{**changes[1000000],key:[-1]}})
    changes[600000]['clean']=[0]
    assert not gate(changes)
