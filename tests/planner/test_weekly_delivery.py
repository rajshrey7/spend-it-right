import pytest

from eval.weekly_delivery import DATES, FINAL, inputs, np, outcomes


def test_no_future_activity_in_delivery_inputs():
    d = DATES[0]
    prior = np.arange(d - 140, d, 4)
    before = inputs(prior, d)
    after = inputs(np.r_[prior, d, d, d + 5, d + 27], d)
    assert before[0] == after[0]
    np.testing.assert_array_equal(before[1], after[1])
    assert sum(before[0][:16]) == 28


def test_delivery_horizon_never_reaches_final():
    d = FINAL - 28
    assert DATES[-1] == d
    assert outcomes(np.array([d - 1, d, d + 27, d + 28]), d).tolist() == [True, True, False]
    with pytest.raises(ValueError):
        outcomes(np.array([]), d + 1)
