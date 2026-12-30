"""No corpus or provider access in these temporal negative controls."""
import pytest
from .historical_helpers import splits,neighbors,day,np
from .historical_helpers import past,evaluate


def test_donors_are_earlier_training_creators_only():
    rows=np.array([[0,1],[1,30],[1,54],[2,53],[3,58],[4,60],[0,160],[1,161]])
    train=np.array([True,True,True,True,False,True,False,False])
    tune=rows[:,1]>=160
    fold=np.array([0,1,2,0,0])
    seen=[]
    for d,q in splits(rows,train,tune,fold):
        assert train[d].all()
        assert not set(rows[d,0]) & set(rows[q,0])
        assert np.all(rows[d,1]+7<=rows[q,1].min())
        if 5 in q:
            assert 3 in d and 2 not in d
        seen.extend(q)
    assert sorted(seen)==np.flatnonzero(train|tune).tolist()


def test_plan_ignores_future_and_immature_text_and_outcomes():
    posts=[(i,str(i),i+1,'series','tag') for i in range(100)]
    for planning,first_hidden in [(False,74),(True,73)]:
        def calc(p):
            return past(p,np.array([80]),planning)
        altered=[(i,k,999999,'new','other') if i>=first_hidden else (i,k,v,t,m)
                 for i,k,v,t,m in posts]
        np.testing.assert_array_equal(calc(posts),calc(altered))
        altered[first_hidden-1]=(first_hidden-1,'key',100000,'special','special')
        assert not np.array_equal(calc(posts),calc(altered))


def test_neighbors_exclude_zero_matches():
    from scipy.sparse import csr_matrix
    x=csr_matrix([[1.,0],[1.,0],[0,1.]])
    result=neighbors(x,csr_matrix([[1.,0],[0,0]]),np.array([1,3,500]))
    np.testing.assert_allclose(result,[[1,1,2,2],[0,0,0,0]])


def test_calibration_cannot_include_proxy_or_check():
    y=np.zeros(4)
    q=np.zeros((4,3))
    fit=np.array([True,False,False,False])
    for proxy,check in [(fit,~fit),(~fit,fit)]:
        with pytest.raises(ValueError,match='rehearsal'):
            evaluate(y,q,fit,check,proxy,np.arange(4),q)


def test_forbid_late_dates():
    with pytest.raises(ValueError,match='Invalid history'):
        past([(1,'k',1,'','')],np.array([day('2019-07-29')]))



def test_tag_count_uses_the_json_array():
    from .historical_helpers import tag_count
    assert tag_count('["one, two","a|b",""]')==2
    assert tag_count('null')==tag_count('[]')==0
    assert tag_count('"gaming, headsets"')==2
