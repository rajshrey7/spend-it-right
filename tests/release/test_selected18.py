"""Synthetic-only selected stack and v2 transport checks."""
from unittest.mock import patch
from urllib.error import HTTPError
import pytest
from eval.release import gate, pacing, run
from .test_release_pipeline import fixture
from src.planner.active import overlay


def test_prior_attempt_blocks_new_output_folder(tmp_path,monkeypatch):
    monkeypatch.setattr(gate,'TAG',gate.V2_TAG)
    assert gate.journal(tmp_path)==tmp_path/'journal_v2'
    old=tmp_path/'journal'
    old.mkdir()
    (old/'evaluation.once').write_text('claimed')
    with pytest.raises(PermissionError):
        gate.journal(tmp_path)
    assert (old/'evaluation.once').read_text()=='claimed'


def test_v2_synthetic_checkpoints_and_retries(tmp_path):
    data=list(fixture())
    data[1]['tag']=gate.V2_TAG
    bundle=run.prepare(*data)
    now=[0.]
    starts=[]
    def send(prompt):
        starts.append(now[0])
        if len(starts)==1:
            raise TimeoutError()
        if len(starts) in (2,3):
            raise HTTPError('https://example.invalid',{2:503,3:429}[len(starts)],'fixture',{},None)
        return dict(modelVersion='synthetic',usageMetadata={},candidates=[dict(
            finishReason='STOP',content=dict(parts=[dict(text='{"views":22}')]))])
    with patch.object(pacing,'time') as clock:
        clock.time.side_effect=clock.monotonic.side_effect=lambda:now[0]
        clock.sleep.side_effect=lambda s:now.__setitem__(0,now[0]+s)
        result=run.evaluate(bundle,tmp_path,range(20),send,lambda m:'0.0001',expires_at=5000)
    assert starts[:4]==[0,10,30,70] and len(starts)==203
    assert min(b-a for a,b in zip(starts,starts[1:]))>=5
    assert result['paired']['status']=='COMPLETE'
    assert len(list(tmp_path.glob('reply-*.json')))==200


def test_overlay_propagates_to_every_slot():
    group={'c':dict.fromkeys(('expected','scores','upper','low'),[50,75,100])}
    details={'c':{'prob':[.5,.25,.25]}}
    overlay(group,details,{'c':[.83,.75,.5,.25]})
    for key in ('expected','scores','upper','low'):
        assert group['c'][key]==[75,125,150]
    assert details['c']['prob']==[.75,.5,.25]
    assert group['c']['audit_probability']==.83
    with pytest.raises(ValueError):
        overlay(group,details,{'c':[.83,.1,.2,.25]})
