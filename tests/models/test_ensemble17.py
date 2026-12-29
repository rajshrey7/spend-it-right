import pytest

from eval.ensemble17 import day, design, masks, metrics, np


def test_training_and_interval_rehearsal_dates():
    days = np.array([day(d) for d in ("2019-06-02","2019-06-03","2019-06-10",
                                     "2019-06-23","2019-06-24","2019-07-01","2019-07-07")])
    train, tune, fit, check = masks(days)
    assert days[train].tolist() == [day("2019-06-02")]
    assert days[tune][fit].tolist() == [day("2019-06-10"),day("2019-06-23")]
    assert days[tune][check].tolist() == [day("2019-07-01"),day("2019-07-07")]
    with pytest.raises(ValueError):
        masks(np.append(days,day("2019-07-08")))


def test_plan_rejects_caption_and_target_information():
    rows = np.zeros((3,28))
    history = np.zeros((3,11))
    plan = design(rows,history,None,"plan")
    rows[:,:5] = 90
    rows[:,21:] = 15
    text = np.ones((3,29))
    np.testing.assert_array_equal(design(rows,history,text,"plan"),plan)
    assert plan.shape == (3,27)
    assert design(rows,history,text,"caption").shape == (3,63)


def test_later_outcomes_do_not_move_interval():
    fit = np.arange(20)<10
    q = np.tile([-1.,0.,1.],(20,1))
    y = np.full(20,1.5)
    def run(test):
        return metrics(q,y,fit,test,np.arange(20),q,q)
    first = run(~fit)
    y[~fit] = -20
    last = run(~fit)
    assert first["correction"] == last["correction"] == .5
    assert first["coverage"] == 1 and last["below"] == 1
    with pytest.raises(ValueError):
        run(fit)
