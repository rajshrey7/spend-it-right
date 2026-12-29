"""Synthetic planner checks. No official outcomes, external calls or release runnable."""
import pytest
from eval.planner17 import (np, objective, delivery_gate, choose_cut, pool_for, realized,
                            DATES, rates, adaptive)
from eval.planner17_inputs import day, visible, fold_map, corrupt, lag


def test_strict_planner_cutoff_every_origin():
    for ds in DATES:
        d = day(ds)
        assert d+28<=day('2019-08-05')
        history = [(d-lag-1,'ok'),(d-lag,'edge'),(d-1,'new'),(d,'future')]
        assert [r[1] for r in visible(history,d)]==['ok']


def test_shrink_and_nested_publication():
    x = dict(prob=[1,.5,0],learned=[.9,.4,.1],q=np.log(2),S=2.,u=99,low=0.)
    np.testing.assert_allclose(objective(x,0,1,.1,False,True),np.array([1,1.5,1.5])*369)
    np.testing.assert_allclose(objective(x,0,.5,.1,True,True),np.array([.9,1.3,1.4])*184)
    assert objective(x,0,.25,.25,False,False)==[99,148.5,148.5]
    with pytest.raises(ValueError):
        objective(dict(x,prob=[.4,.5,0]),0,1,.1,False,True)


def test_gate_considers_both_budgets_and_stress():
    ref = [5,6,0,0]
    assert delivery_gate(ref,[5,7,1,2])
    assert not delivery_gate(ref,[4,9,1,2])
    assert not delivery_gate(ref,[8,5,1,2])
    assert not delivery_gate(ref,[8,7,1,-2])


def test_clean_intervention_ceiling_and_no_stress_identity():
    table = {.5:[2,10,100,12],.65:[1,9,100,12],.8:[0,8,100,12]}
    assert choose_cut(table)==.65
    d = dict(inputs={'a':dict(audit=.3),'b':dict(audit=.1),'*a':dict(audit=.92)},
             altered={'a':'spike','b':'deletion'})
    assert rates({'date':d},.5)==[0,1,2,1]
    assert pool_for(d,True)=={'a':dict(audit=.92)}
    assert set(pool_for(d,False))=={'a','b'}
    assert realized({'a':2,'b':3},{'a':[1000,1000],'b':[20]},d['altered'].keys()-{'b'})==20


def test_swaps_never_use_a_donor_from_other_fold():
    histories = {i:[(j,(i,j),100,'title','',i%2) for j in range(60)] for i in range(100)}
    folds = fold_map(histories)
    edits = corrupt(histories,list(histories),folds,42)
    assert len(edits)==20
    for k,(issue,h) in edits.items():
        if issue=='swap':
            assert all(folds[r[1][0]]==folds[k] and r[5]!=k%2 for r in h[-5:])
    with pytest.raises(ValueError):
        corrupt(histories,list(histories),folds,100)


def test_v2_calibration_receives_probabilities_exactly_once(monkeypatch):
    import eval.planner17_inputs as prep
    class Model:
        def predict(self,x,num_threads):
            return np.column_stack([1-x,x])
    x = np.array([.01,.2,.9,.999])
    def identity(raw,y):
        np.testing.assert_allclose(raw,x)
        return 1.,0.
    monkeypatch.setattr(prep,'calibrator',identity)
    np.testing.assert_allclose(prep.calibrated(Model(),x,None)(x),x)


def test_adaptive_shrinks_noisier_creators_more():
    w = adaptive({'quiet':dict(q=.2,S=2,low=.1),'volatile':dict(q=.2,S=2,low=-1)})
    assert 0<w['volatile']<w['quiet']<1
