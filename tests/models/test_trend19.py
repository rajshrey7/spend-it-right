"""Safety checks for the weekly Scout experiment, synthetic counts only."""
import pytest
from eval.trend19 import np, extra, persistence, available, start, train, hits


@pytest.mark.parametrize("fn",[extra,persistence])
def test_future_activity_and_creator_permutation(fn):
    x = np.random.default_rng(19).integers(0,5,(36,7,9))
    before = fn(x,28)
    x[28:] = 9999
    np.testing.assert_array_equal(before,fn(x,28))
    np.testing.assert_allclose(before,fn(x[:28,:,::-1],28))
    with pytest.raises(ValueError):
        fn(x,7)


def test_creator_days_are_not_adopters():
    x = np.zeros((8,2,4),int)
    for j in range(4):
        x[4+j,0,0] = x[4+j,1,j] = 1
    a,b = extra(x,8)
    assert a[0]==1 and b[0]==4
    assert a[5]>b[5] and a[6]>b[6]
    assert np.isfinite(persistence(x,8)).all()


def test_training_requires_completed_windows():
    samples = [(start+i,) for i in (-42,-41,-28,-27,0)]
    assert available(samples,start-14)==samples[:1]
    assert available(samples,start+28)==samples[:3]


def test_scoring_does_not_fit_to_forecast_outcomes():
    rng = np.random.default_rng(19)
    samples = [(i,rng.normal(size=(50,3)),np.repeat([3,2,1,0],[10,10,10,20]),
                rng.normal(size=50)) for i in range(10)]
    models = train(samples[:-1])
    test = samples[-1]
    expected = hits(models,test)
    test[3][:] = 999
    assert hits(models,test)==expected
    assert all(0<=v<=10 for v in expected.values())
