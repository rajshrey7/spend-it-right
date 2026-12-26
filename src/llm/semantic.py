"""Live evidence and validated replay. Reviewed legacy fixtures stay separate."""
import json
from pathlib import Path
from .adapter import request_key,config
from .language import RULE,ResolverError

FIELDS={
    'creator':'f1','audit_distrust_percentile':'f2','topic_fit':'f3',
    'avoidance_share':'f4','planner_value_per_rupee':'f5','trend_log_growth':'f6',
    'trend_rank_eligible':'f7','intel_first_slot_expected_views':'f8',
    'intel_first_slot_low':'f9','intel_first_slot_high':'f10',
    'intel_view_interval_width':'f11','audit_strongest_relative_signal':'f12'
}
PROMPT=RULE+"""
The schema keys are creator_id, action, cited_fact_ids and reason.
Copy facts.f1 verbatim into creator_id. In cited_fact_ids list bare keys
such as "f1", "f2", "f6", "f8". In reason write exactly the same set
with double braces. Include the creator, an audit percentile, a trend fact,
and an Intel fact. Never write literal digits, percentages, currency,
actions containing digits or creator IDs in reason. Return one JSON object.
Example reason: "Limit {{f1}} because distrust {{f2}} outweighs forecast
growth {{f6}} and expected views {{f8}}."

Use agents as a field-to-fact map. Read values only from facts. Higher log growth,
lower rank and higher expected views favor buying. Weigh downside and interval
width against distrust and avoidance. A strongest signal describes relative rank,
not proof of misconduct. Explain the tradeoff. Cite Intel, Trend and Audit facts
when available. Use only placeholders like {{f12}} for values in prose.
"""

def resolve(adapter,facts,validate,safe):
    payload=dict(agents={k:v for k,v in FIELDS.items() if v in facts},facts=facts)
    key,prompt=request_key('resolver',payload,PROMPT)
    replayed=False
    if not adapter.live and not getattr(adapter,'offline',False):
        path=Path('work/gemini_resolver.jsonl')
        if path.exists():
            for line in reversed(path.read_bytes().splitlines()):
                try:
                    row=json.loads(line)
                    if row['prompt']==prompt and row['model']==config['model'] and row['receipt']['mode']=='live':
                        if row['receipt']['key']!=key or row['receipt']['error']:
                            continue
                        adapter.cache[key]=dict(response=row['response'],usage=row['usage'])
                        replayed=True
                        break
                except (ValueError,KeyError,TypeError):
                    continue
        if key not in adapter.cache and 'f12' in facts:
            legacy={k:v for k,v in facts.items() if k in ('f1','f2','f3','f4','f5','f6')}
            fixture,_=request_key('resolver',legacy,RULE)
            if fixture in adapter.cache:
                decision=adapter.ask('resolver',legacy,RULE,validate,safe)
                return dict(decision,evidence_source='Reviewed legacy fixture' if not decision.get('fallback') else 'Fallback')
    def checked(obj):
        result=validate(obj)
        cites=set(result['cited_fact_ids'])
        if not cites.intersection(('f8','f9','f10','f11')) or not cites.intersection(('f6','f7')) or not cites.intersection(('f2','f12')):
            raise ResolverError('missing_agent_citations')
        return result
    decision=adapter.ask('resolver',payload,PROMPT,checked,safe)
    if decision.get('fallback'):
        return dict(decision,evidence_source='Safe fallback')
    return dict(decision,evidence_source='Gemini receipt replay' if replayed else 'Semantic resolver')
