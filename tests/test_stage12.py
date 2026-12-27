import json
import time
from decimal import Decimal
from unittest.mock import patch
import pytest
from app.app import handle, budgets
from app import runtime
from src.llm import adapter
from src.llm.language import parse

QUESTION = 'Could you tell me why C0275 missed the cut?'
EDIT = 'Limit everyone to 2 posts and cut budget to 6 lakh'
TEXT = 'NovaSound gaming headset for students, focus on PC gaming and technology reviews. Budget 10 lakh. Avoid violence'


@pytest.fixture
def campaign():
    a = handle(dict(op='brief', date='2019-06-17', text=TEXT), offline=True)
    return handle(dict(op='solve', ticket=a['ticket']), offline=True)


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv('LIVE_LLM', '1')
    monkeypatch.setenv('GEMINI_API_KEY', 'fixture')
    monkeypatch.setattr(adapter, 'service', adapter.Spend('0.1'))
    monkeypatch.setattr(adapter, 'generate_raw', provider)


def provider(prompt, timeout, options):
    request = json.loads(prompt)
    payload = request['input']
    if request['task'] == 'brief':
        result = dict(topics=['gaming'], budget_inr=1000000)
    elif request['task'] == 'compound':
        result = dict(changes=payload['proposed'])
    else:
        result = dict(text=payload['evidence'])
    assert set(options['responseSchema']['required']) <= result.keys()
    raw = '```json\n' + json.dumps(result) + '\n```'
    return dict(candidates=[dict(content=dict(parts=[dict(text=raw)]))],
                usageMetadata=dict(promptTokenCount=120, candidatesTokenCount=40))


def ask(p, text=QUESTION, offline=False):
    return handle(dict(op='edit', version=p['version'], text=text), offline=offline)


def test_natural_offline(campaign):
    for text in (QUESTION, "Why wasn't C0275 selected?", 'Why did you pick C0230 over C0275?'):
        result = ask(campaign, text, True)
        assert 'C0275 was left out' in result['answer']
        assert result['plan_hash'] == campaign['plan_hash']
        if 'C0230' in text:
            assert 'C0230' in result['answer']
    assert 'distrust' in ask(campaign, 'What is the biggest risk in this plan?', True)['answer']
    with pytest.raises(ValueError):
        ask(campaign, 'Why C9999?', True)


def test_live_schema_and_budget_lineage(campaign, live):
    brief = handle(dict(op='brief', date='2019-06-17', text=TEXT))
    assert brief['calls'][0]['mode'] == 'live' and not brief['calls'][0]['error']
    reply = ask(campaign)
    assert 'C0275' in reply['answer']
    assert Decimal(reply['llm_cost_usd']) == Decimal('0.000090')
    preview = ask(campaign, EDIT)
    assert preview['calls'][0]['task'] == 'compound' and not preview['calls'][0]['error']
    updated = handle(dict(op='solve', ticket=preview['ticket']), offline=True)
    assert updated['limits']['max_posts'] == 2 and updated['brief']['budget_inr'] == 600000
    assert budgets[updated['version']] is budgets[campaign['version']]


@pytest.mark.parametrize('suffix', [' 99', ' {{f999}}', ' %'])
def test_reject_invented_evidence(campaign, live, suffix):
    def invalid(prompt, timeout, options):
        raw = provider(prompt, timeout, options)
        raw['candidates'][0]['content']['parts'][0]['text'] = json.dumps(
            dict(text=json.loads(prompt)['input']['evidence'] + suffix))
        return raw
    with patch.object(adapter, 'generate_raw', invalid):
        reply = ask(campaign)
    assert reply['calls'][-1]['mode'] == 'offline'
    assert not reply['answer'].endswith(suffix)
    assert Decimal(reply['llm_cost_usd']) == Decimal('0.000180')


def test_cap_and_deadline(campaign, live):
    adapter.service.limit = Decimal(0)
    with patch.object(adapter, 'generate_raw') as call:
        reply = ask(campaign)
        call.assert_not_called()
    assert reply['calls'][0]['error'] == 'spend_cap'
    adapter.service.limit = Decimal('0.1')
    a = adapter.Adapter(provider=lambda *_: time.sleep(.5), budget_seconds=.2)
    a.spend = adapter.Spend('.01')
    assert parse(TEXT, a)['budget_inr'] == 1000000
    assert a.events[0]['error'] == 'TimeoutError'
    assert a.events[0]['incremental_usd'] is None and a.spend.used > 0


def test_cache_isolation(campaign):
    before = runtime.shares.cache_info().hits
    again = handle(dict(op='brief', date=campaign['date'], text=TEXT), offline=True)
    original = campaign['items'][0].copy()
    campaign['items'][0][1] = 99
    p = handle(dict(op='solve', ticket=again['ticket']), offline=True)
    assert p['items'][0] == original and runtime.shares.cache_info().hits >= before + 2
    assert p['flips'] == campaign['flips']
