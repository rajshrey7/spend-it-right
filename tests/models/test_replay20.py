from eval.early20 import FIRST, DATES, STOP, prior
from eval.replay20 import assess
import pytest


def test_no_overlap():
    days = [d+i for d in DATES for i in range(28)]
    assert len(days)==len(set(days))==168
    assert max(days)<STOP


def test_maturity():
    past = prior([(FIRST-i,'a',10) for i in (8,7,1,0)],FIRST)
    assert [r[2] for r in past]==[10,None,None]


def test_cancellations_and_zeroes():
    ticket = dict(day=FIRST,plan={'a':3,'b':1},altered=[])
    history = {'a':[(FIRST,'a',100),(FIRST+28,'b',200)],'b':[(FIRST+27,'d',33)]}
    row = assess(ticket,history)
    assert row['views']==133 and row['no_top']==33 and row['last_loss']==33
    assert row['missed']==[0,1,1]
    ticket['altered']=['a']
    assert assess(ticket,history)['views']==33
    ticket['day']=STOP
    with pytest.raises(ValueError):
        assess(ticket,history)
