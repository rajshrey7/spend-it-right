import json
from unittest.mock import patch

from app.app import handle
from src.llm import adapter


def test_live_interactive_deadlines_and_check_preview(monkeypatch):
    monkeypatch.setenv('LIVE_LLM','1')
    monkeypatch.setenv('GEMINI_API_KEY','fixture')
    monkeypatch.setattr(adapter,'service',adapter.Spend('0.10'))
    seen = {}

    def provider(prompt, timeout, options):
        req=json.loads(prompt)
        task=req['task']
        seen[task]=timeout
        if task=='brief':
            assert 'gameplay' in req['instruction']
            result=dict(topics=['gaming headset'],budget_inr=1000000)
        elif task=='question':
            result=dict(text=req['input']['evidence'])
        elif task=='compound':
            result=dict(changes=req['input']['proposed'])
        else:
            result=dict(intent='set_budget',value='800000')
        return dict(candidates=[dict(content=dict(parts=[dict(text=json.dumps(result))]))],
                    usageMetadata=dict(promptTokenCount=40,candidatesTokenCount=20))

    with patch.object(adapter,'generate_raw',provider):
        preview=handle(dict(op='brief',text='Studio Arc gaming headset 10 lakh',date='2019-06-17'))
        review=preview['topic_review']
        assert review['before']<4<=review['after']
        assert 'gaming' in review['added']
        assert preview['inputs']['brief']['topics']==['gaming headset']+review['added']
        plan=handle(dict(op='solve',ticket=preview['ticket']),offline=True)
        assert plan['eligible']==review['after']
        for text in ('Could you tell me why C0275 missed the cut?', 'budget 8 lakh',
                     'Limit everyone to 2 posts and cut budget to 6 lakh'):
            reply=handle(dict(op='edit',text=text,version=plan['version']))
            assert reply['calls'][0]['mode']=='live' and not reply['calls'][0]['error']
    assert 6.2<seen.pop('brief')<=6.5
    assert set(seen)=={'edit','compound','question'}
    assert all(4.2<t<=4.5 for t in seen.values())


def test_no_unrelated_or_restricted_broadening():
    from app.runtime import review_topics
    from src.llm.language import LIMITS
    for text in ('Gaming headset only','Sunscreen','Protein snack without gaming'):
        brief=dict(topics=['unmatched product'],budget_inr=600000,avoid=['gore'],excluded_creators=['C0275'])
        review=review_topics(dict(ds='2019-06-17',limits=LIMITS,brief=brief),text)
        assert review==dict(before=0,after=0,added=[])
        assert brief['topics']==['unmatched product']


def test_fast_filter_preserves_word_boundaries_and_unicode():
    from app import runtime
    terms=('gaming','pc build','kill')
    texts=['GAMING','pregaming','pc builds','PC BUILD','Kill','no match','killjoy']
    with patch.object(runtime,'pools',{'fixture':{'example':dict(texts=texts)}}):
        assert runtime.shares('fixture',terms)['example']==3/7


def test_exact_campaign_replay_and_shared_resolver_timeout(monkeypatch):
    monkeypatch.setenv('LIVE_LLM','1')
    monkeypatch.setenv('GEMINI_API_KEY','fixture')
    monkeypatch.setattr(adapter,'service',adapter.Spend('0.10'))
    budget=adapter.Spend('0.01')
    calls=[]
    def send(prompt,timeout):
        calls.append(timeout)
        return '{"result":"ok"}',dict(promptTokenCount=10,candidatesTokenCount=10)
    def ask(payload,seconds):
        a=adapter.Adapter(provider=send,cache={},budget_seconds=seconds)
        a.spend=budget
        a.ask('resolver',payload,'fixture',lambda obj:obj['result'],lambda:None)
        return a.events[0]
    assert ask({'f1':'original'},3.5)['mode']=='live'
    assert ask({'f1':'original'},.5)['mode']=='cache'
    assert ask({'f1':'changed'},.5)['error']=='deadline'
    assert len(calls)==1 and 3.2<calls[0]<=3.5
