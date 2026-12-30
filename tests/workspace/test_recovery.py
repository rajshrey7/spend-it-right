"""Cancellation simulations share the approved plan's reviewed constraints."""
from copy import deepcopy

import pytest

from app import app


@pytest.fixture
def plan():
    preview = app.handle(dict(op='brief', text='Acme gaming headset 6 lakh',
                              date='2019-06-10'), offline=True)
    return app.handle(dict(op='solve', ticket=preview['ticket']), offline=True)


def test_recovery_conserves_spend_and_expected_views(plan):
    original = deepcopy(plan)
    slots = dict(app.reviewed_pools[plan['version']])
    for creator, *_ in plan['items']:
        request = dict(op='recovery', version=plan['version'], creator=creator)
        result = app.handle(request, offline=True)
        assert result == app.handle(request, offline=True)
        point = result['point']
        order = {r['creator']:r['posts'] for r in point['allocation']}
        assert creator not in order
        assert all(n <= slots[k] for k,n in order.items())
        assert point['spent'] <= plan['brief']['budget_inr']
        assert sum(r['change'] for r in result['changes']) == point['spent']-plan['spent']
        assert result['retained'] + result['lost'] == pytest.approx(plan['expected'])
        assert result['retained'] + result['recovered'] == pytest.approx(point['expected'])
        assert result['p10'] == app.simulate(order,app.snapshots()[plan['date']])['p10']
    assert plan == original


def test_recovery_rejects_missing_or_required_creator(plan,monkeypatch):
    request = dict(op='recovery', version=plan['version'], creator='unbooked')
    with pytest.raises(ValueError,match='booked creator'):
        app.handle(request)
    request['creator'] = plan['items'][0][0]
    monkeypatch.setitem(plan,'forced',[request['creator']])
    with pytest.raises(ValueError,match='required-creator'):
        app.handle(request)


def test_recovery_infeasible(plan,monkeypatch):
    slots = tuple((k,n) for k,n,*_ in plan['items'][:4])
    monkeypatch.setitem(app.reviewed_pools,plan['version'],slots)
    result = app.handle(dict(op='recovery',version=plan['version'],creator=slots[0][0]))
    assert not result['feasible'] and 'No feasible plan' in result['reason']
