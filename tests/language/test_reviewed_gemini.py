"""Replay the reviewed development brief with no secret or private archive."""
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from app.app import handle, pools
from src.llm.adapter import charge
from src.llm.language import TOKEN


def test_reviewed_gemini_replay(monkeypatch, tmp_path):
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.setenv('LIVE_LLM', '0')
    path = Path('src/llm/reviewed_gemini.jsonl')
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    assert len(rows) == len({r['receipt']['key'] for r in rows}) == 5
    for row in rows:
        assert charge(row['usage']) == row['receipt']['original_usd']
        assert row['receipt']['attempt'] == 0
    assert sum(Decimal(charge(r['usage'])) for r in rows) == Decimal('0.00246525')

    def isolated(name):
        return path if name == path.as_posix() else tmp_path / 'absent'

    with patch('src.llm.semantic.Path', isolated):
        preview = handle(dict(op='brief', date='2019-06-10', text='Acme gaming headset 6 lakh'))
        plan = handle(dict(op='solve', ticket=preview['ticket']))
    assert Decimal(plan['llm_cost_usd']) == 0
    assert len(plan['ledger']) == 5
    assert plan['moved_inr'] == 120000
    selected = {item[0]: item[1] for item in plan['items']}
    for ruling, row in zip(plan['ledger'], rows):
        assert ruling['evidence_source'] == 'Gemini receipt replay · gemini-3.1-flash-lite'
        assert ruling['calls'][0]['mode'] == 'cache'
        assert ruling['calls'][0]['key'] == row['receipt']['key']
        assert set(TOKEN.findall(ruling['reason'])) == set(ruling['cited_fact_ids']) <= ruling['facts'].keys()
        alt = ruling['without']
        delta = {k: (alt.get(k, 0) - selected.get(k, 0)) * pools[plan['date']][k]['person'][1]
                 for k in selected.keys() | alt.keys() if selected.get(k) != alt.get(k)}
        assert delta == ruling['counter_delta']
        assert sum(max(0, v) for v in delta.values()) == ruling['reallocated']
        assert ruling['reallocated'] == (120000 if ruling['creator_id'] == 'C1288' else 0)
