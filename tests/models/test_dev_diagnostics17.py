from eval.dev_diagnostics17 import nested, np, day
from eval.audit_metrics17 import performance
from eval.auditor_v2 import partition, peaks, gaps, lexical, calibrator


def test_nested_creators_never_fit_or_calibrate():
    dates = np.repeat([day("2019-06-02"),day("2019-06-10"),day("2019-07-01")],2)
    ids = np.tile([1,2],3)
    train,tune,fit,check,unseen = nested(dates,ids,[2])
    assert ids[train].tolist()==[1]
    assert ids[tune][fit].tolist()==[1]
    assert ids[tune][check & unseen].tolist()==[2]
    assert ids[tune][check & ~unseen].tolist()==[1]


def test_pairwise_auc_handles_ties_and_sign():
    y = np.array([0,0,1,2])
    assert performance(y,np.ones(4)) == .5
    assert performance(y,y) == 1
    assert performance(y,-y) == 0


def test_calibration_is_disjoint_and_order_preserving():
    roster = dict.fromkeys(range(1350))
    a,b,c = map(set,partition(roster))
    assert (len(a),len(b),len(c)) == (720,180,450)
    assert a|b|c == set(roster)
    slope,offset = calibrator(np.array([.1,.7,.6,.9]),np.arange(4))
    assert slope>0 and np.isfinite(offset)


def test_fortnight_requires_support_and_is_scale_invariant():
    d = np.arange(90)
    v = np.full(90,10.)
    v[35] = 5000
    single = peaks(d,v)
    v[36:49] = 50
    sustained = peaks(d,v)
    np.testing.assert_allclose(peaks(d,v*27),sustained,atol=1e-10)
    assert sustained[2]>single[2] and sustained[4]>single[4]
    assert np.isfinite(peaks(d,v*0)).all()


def test_local_gap_and_held_back_vocabulary():
    assert gaps(np.array([1,2,3,23,24,25]))[0] == 20
    old = [(None,None,None,"gaming headset")]*20
    tail = [(None,None,None,"orchard blossom")]*5
    assert lexical(old+tail)[:4] == [0,0,0,1]
    assert lexical(old+tail)[4] > lexical(old)[4]
