from datetime import timedelta
from random import Random
import pytest
from eval.supervised_audit import split, augment, features, counts, dates, np


def history(title="game"):
    return [(dates[-1]-timedelta(days=90-i),str(i),20+i,title,None,title) for i in range(90)]


def test_donor_pools_are_disjoint():
    data = {i:[] for i in range(1350)}
    a,b = split(data)
    assert len(a)==900 and len(b)==450 and not a.keys() & b.keys()
    assert split(dict(reversed(list(data.items()))))==(a,b)


def test_augmentation_boundaries():
    rows = history()
    donor = history("sports")
    spike, gap, swap = [augment(rows,k,donor,Random(8)) for k in ("spike","deletion","swap")]
    changed = [i for i,(a,b) in enumerate(zip(rows,spike)) if a!=b]
    assert changed==list(range(changed[0],changed[0]+14))
    assert all(spike[i][2]==rows[i][2]*5 for i in changed)
    assert len(gap)==60
    assert swap[:-5]==rows[:-5] and swap[-5:]==donor[-5:]
    assert rows==history()


def test_evidence_excludes_ids_and_rejects_out_of_window():
    rows = history()
    lo,hi = rows[0][0],dates[-1]
    x = features(rows,lo,hi)
    assert np.isfinite(x).all()
    np.testing.assert_array_equal(x,features([(d,"ignored",*r) for d,_,*r in rows],lo,hi))
    with pytest.raises(ValueError):
        features(rows,lo,hi-timedelta(days=1))


def test_only_ten_flags_with_tied_scores():
    scores = dict.fromkeys(range(50),1.)
    assert counts(scores,scores,{0:"swap",9:"deletion",10:"spike"})==[0,1,1,2]
