import pytest
from eval.channel_history import day, np, weekly_features, weekly_records, recurring


def test_filters_before_parsing_metrics():
    data = iter([
        b"channel\tcategory\tdatetime\tviews\tdelta_views\tsubs\tdelta_subs\n",
        b"other\tignored\t2019-01-01\tinvalid\n",
        b"dev\tignored\t2019-08-05\tinvalid\n",
        b"dev\tignored\t2019-06-23 00:00:00\t2000\t0\t500\t0\n",
    ])
    assert weekly_records(data, {"dev"}) == {"dev": [(day("2019-06-23"), 2000, 500)]}


def test_snapshot_boundaries_and_missing_weeks():
    rows = [(0,100,20),(28,200,30),(56,400,50)]
    def x(r):
        return weekly_features(r, np.array([70,77]), np.array([20,20]))
    actual = x(rows)
    assert np.isfinite(actual[0]).all() and np.isnan(actual[1]).all()
    np.testing.assert_allclose(x(rows+[(57,9000000,85000)])[0], actual[0])
    assert np.isnan(x(rows[1:])).all()
    with pytest.raises(ValueError):
        x(rows + [rows[-1]])
    with pytest.raises(ValueError):
        weekly_features(rows, np.array([70]), np.array([20]), buffer=7)


def test_recurring_series_only_uses_mature_views():
    from scipy.sparse import csr_matrix
    titles = csr_matrix(np.tile([1., 0.], (14,1)))
    views = np.full(14, 50)
    def features():
        return recurring(titles, views, np.full(14,10), np.array([12]), np.array([50]))
    original = features()
    views[10:] = 900000
    titles = csr_matrix(np.array([[1.,0.]]*10+[[0.,1.],[0.,1.],[1.,0.],[0.,1.]]))
    np.testing.assert_array_equal(original, features())
    views[9] = 100
    assert features()[0,2] > original[0,2]
    with pytest.raises(ValueError):
        recurring(titles, views, np.full(14,13), np.array([12]), np.array([50]))
